import os
import tempfile

from data_utils import calculate_average, clean_sensor_file, parse_date, sector_stats, to_float, validate_row
from main import DEFAULT_ACTIONS, load_models
from models import MissionManager, Resource, risk_level

HEADER = "record_id,timestamp,sensor_id,sector_id,metric,value,unit\n"
HERE = os.path.dirname(os.path.abspath(__file__))


def run_clean(text):
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
        f.write(text)
    try:
        return clean_sensor_file(f.name)
    finally:
        os.remove(f.name)


def make_manager():
    resources, strategies, population = load_models(HERE)
    return MissionManager(resources, strategies, population)


def test_empty_file():
    for text in ("", HEADER):
        res = run_clean(text)
        assert res["valid"] == [] and res["removed"] == 0
        assert sector_stats(res["valid"])["OXY-02"]["mean"] is None
    assert calculate_average([]) is None


def test_boundary_values():
    cases = [("OXY-02", "oxygen", 0, "%"), ("OXY-02", "oxygen", 100, "%"),
             ("HAB-01", "temperature", -50, "C"), ("HAB-01", "temperature", 60, "C"),
             ("OXY-02", "oxygen", 100.01, "%"), ("HAB-01", "temperature", 61, "C")]
    rows = "".join(f"R{i},2042-12-19 00:0{i},S01,{s},{m},{v},{u}\n" for i, (s, m, v, u) in enumerate(cases))
    res = run_clean(HEADER + rows)
    assert len(res["valid"]) == 4 and res["reasons"]["out_of_range"] == 2


def test_duplicate_row():
    line = "R1,2042-12-19 00:00,S01,OXY-02,oxygen,50,%\n"
    res = run_clean(HEADER + line + line)
    assert len(res["valid"]) == 1 and res["reasons"]["duplicate"] == 1


def test_zero_consumption_and_zero_stock():
    assert Resource("R", "water", "H2O-04", 100, 50, 0, "L").remaining_hours() is None
    assert risk_level(None) == "STABLE"
    both_zero = Resource("R", "water", "H2O-04", 100, 0, 0, "L")
    assert both_zero.remaining_hours() == 0 and both_zero.risk_level() == "CRITICAL"


def test_invalid_action_codes():
    manager = make_manager()
    for bad in (["A9"], ["A1", "A1"], ["A1", "A2", "A3", "A4", "A5"], []):
        try:
            manager.evaluate(bad)
        except ValueError:
            continue
        raise AssertionError("ValueError gözlənilirdi: " + str(bad))


def test_cleaning_rules():
    rec, why = validate_row([" r1 ", "19.12.2042 00:01", "S1", " oxy-02 ", "OXYGEN", "12,5%", "%"])
    assert why is None and rec["sector_id"] == "OXY-02" and rec["value"] == 12.5
    assert all(parse_date(s) for s in ("2042-12-19 00:00", "19.12.2042 00:00", "19/12/2042 00:00"))
    assert validate_row(["R", "x", "S", "OXY-02", "oxygen", "1", "%"])[1] == "bad_date"
    assert validate_row(["R", "2042-12-19 00:00", "S", "OXY-02", "oxygen", "nan", "%"])[1] == "non_finite"
    assert to_float("nan") is None and to_float("inf") is None


def test_risk_boundaries():
    got = [risk_level(h) for h in (0, 5.99, 6, 11.99, 12, 23.99, 24)]
    assert got == ["CRITICAL", "CRITICAL", "WARNING", "WARNING", "MONITOR", "MONITOR", "STABLE"]


def test_full_mission_and_no_side_effects():
    res = clean_sensor_file(os.path.join(HERE, "sensors_dirty.csv"))
    assert len(res["valid"]) == 1400 and res["removed"] == 100
    manager = make_manager()
    plan = manager.evaluate(DEFAULT_ACTIONS)
    again = manager.evaluate(DEFAULT_ACTIONS)
    assert plan["energy_after"] == again["energy_after"] == 1500
    assert plan["consumption_after"] == again["consumption_after"] == 120
    assert manager.population == 240 and plan["status"] == "STABILIZED"
    assert abs(plan["colony_hours_after"] - 12.5) < 1e-9


if __name__ == "__main__":
    passed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            passed += 1
            print(f"[OK] {name}")
    print(f"{passed} test keçdi")
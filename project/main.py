import argparse
import os

from build_report import build_html, build_result
from data_utils import (clean_sensor_file, read_csv, sector_stats, to_float, save_json, write_rows)
from models import MissionManager, Resource, Strategy

DEFAULT_ACTIONS = ["A1", "A3", "A5", "A6"]
SENSOR_FIELDS = ["record_id", "timestamp", "sensor_id", "sector_id", "metric", "value", "unit"]


def load_models(data_dir):
    resources = [
        Resource(r["resource_id"], r["resource"], r["sector_id"], to_float(r["capacity"]),
                 to_float(r["available"]), to_float(r["consumption"]), r["unit"])
        for r in read_csv(os.path.join(data_dir, "resources.csv"))
    ]
    strategies = [
        Strategy(s["action_id"], s["name"], to_float(s["energy_add_kwh"]),
                 to_float(s["saving_kwh_per_hour"]), s["tradeoff"], s["sector_id"])
        for s in read_csv(os.path.join(data_dir, "strategies.csv"))
    ]
    population = sum(int(s["population"]) for s in read_csv(os.path.join(data_dir, "sectors.csv")))
    return resources, strategies, population


def write_outputs(out_dir, quality, stats, resources, ctx, result):
    os.makedirs(out_dir, exist_ok=True)
    clean_rows = [dict(r, value=f"{r['value']:.10g}") for r in quality["valid"]]
    write_rows(os.path.join(out_dir, "final.csv"), SENSOR_FIELDS, clean_rows)
    summary = [{"sector_id": s, "count": v["count"], "min": v["min"], "max": v["max"],
                "mean": "" if v["mean"] is None else round(v["mean"], 2)} for s, v in sorted(stats.items())]
    write_rows(os.path.join(out_dir, "sector_summary.csv"), ["sector_id", "count", "min", "max", "mean"], summary)
    res_rows = [{"resource_id": r.resource_id, "resource": r.resource, "sector_id": r.sector_id,
                 "capacity": f"{r.capacity:g}", "available": f"{r.available:g}", "consumption": f"{r.consumption:g}",
                 "unit": r.unit, "reserve_percent": f"{r.reserve_percent():.2f}",
                 "remaining_hours": "" if r.remaining_hours() is None else f"{r.remaining_hours():.2f}",
                 "risk": r.risk_level()} for r in resources]
    write_rows(os.path.join(out_dir, "resource_analysis.csv"), list(res_rows[0].keys()), res_rows)
    save_json(result, os.path.join(out_dir, "mission_result.json"))
    with open(os.path.join(out_dir, "report.html"), "w", encoding="utf-8") as f:
        f.write(build_html(ctx))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default=".")
    parser.add_argument("--out-dir", default=".")
    parser.add_argument("--team", default="Komanda")
    parser.add_argument("--actions", default=",".join(DEFAULT_ACTIONS))
    args = parser.parse_args()
    actions = [a.strip().upper() for a in args.actions.split(",") if a.strip()]
    try:
        quality = clean_sensor_file(os.path.join(args.data_dir, "sensors_dirty.csv"))
        resources, strategies, population = load_models(args.data_dir)
        manager = MissionManager(resources, strategies, population)
        plan = manager.evaluate(actions)
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"Xəta: {exc}")
    stats = sector_stats(quality["valid"])
    result = build_result(args.team, quality, plan)
    ctx = {"team": args.team, "quality": quality, "stats": stats, "resources": resources,
           "population": population, "plan": plan, "target": MissionManager.TARGET_HOURS,
           "energy_capacity": manager.energy.capacity}
    write_outputs(args.out_dir, quality, stats, resources, ctx, result)
    print(f"valid={result['valid']} removed={result['removed']} actions={result['action_ids']} "
          f"colony_hours={result['colony_hours']} status={result['mission_status']}")


if __name__ == "__main__":
    main()
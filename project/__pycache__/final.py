import csv
import math
import os
import sys
from datetime import datetime

DATE_FORMATS = ("%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M", "%d/%m/%Y %H:%M")
RULES = {
    "OXY-02": ("oxygen", "%", 0, 100),
    "PWR-03": ("energy", "%", 0, 100),
    "H2O-04": ("water", "%", 0, 100),
    "AGR-05": ("food", "%", 0, 100),
    "HAB-01": ("temperature", "C", -50, 60),
}
FIELDS = ["record_id", "timestamp", "sensor_id", "sector_id", "metric", "value", "unit"]


def parse_date(text):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


def validate_row(row):
    rec_id, ts, sensor_id, sector, metric, value, unit = (c.strip() for c in row)
    sector, metric = sector.upper(), metric.lower()
    if not rec_id or not sensor_id:
        return None, "empty_id"
    date = parse_date(ts)
    if date is None:
        return None, "bad_date"
    if sector not in RULES:
        return None, "unknown_sector"
    value = value.replace(",", ".")
    if value.endswith("%"):
        value = value[:-1].strip()
    try:
        number = float(value)
    except ValueError:
        return None, "non_numeric"
    if not math.isfinite(number):
        return None, "non_finite"
    exp_metric, exp_unit, low, high = RULES[sector]
    if metric != exp_metric or unit != exp_unit:
        return None, "unit_mismatch"
    if not low <= number <= high:
        return None, "out_of_range"
    return {"record_id": rec_id, "timestamp": date.strftime("%Y-%m-%d %H:%M"),
            "sensor_id": sensor_id, "sector_id": sector, "metric": metric,
            "value": f"{number:.10g}", "unit": unit}, None


def clean_sensors(path):
    valid, reasons, seen = [], {}, set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if not row or all(not c.strip() for c in row):
                reason = "empty_row"
            elif len(row) != 7:
                reason = "wrong_columns"
            elif tuple(row) in seen:
                reason = "duplicate"
            else:
                seen.add(tuple(row))
                record, reason = validate_row(row)
                if record:
                    valid.append(record)
                    continue
            reasons[reason] = reasons.get(reason, 0) + 1
    return valid, reasons


def write_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "."
    try:
        valid, reasons = clean_sensors(os.path.join(data_dir, "sensors_dirty.csv"))
    except OSError as exc:
        raise SystemExit(f"Xəta: {exc}")
    os.makedirs(out_dir, exist_ok=True)
    write_csv(os.path.join(out_dir, "final.csv"), FIELDS, valid)
    print(f"final.csv: {len(valid)} etibarlı sətir; atılan: {sum(reasons.values())} {reasons}")


if __name__ == "__main__":
    main()
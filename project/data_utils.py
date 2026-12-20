import csv
import json
import math
from collections import Counter
from datetime import datetime

DATE_FORMATS = ("%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M", "%d/%m/%Y %H:%M")

RULES = {
    "OXY-02": ("oxygen", "%", 0, 100),
    "PWR-03": ("energy", "%", 0, 100),
    "H2O-04": ("water", "%", 0, 100),
    "AGR-05": ("food", "%", 0, 100),
    "HAB-01": ("temperature", "C", -50, 60),
}

REASON_LABELS = {
    "empty_row": "Boş sətir",
    "wrong_columns": "7 sütundan fərqli sətir",
    "duplicate": "Tam təkrarlanan sətir",
    "empty_id": "Boş ID",
    "bad_date": "Oxunmayan tarix",
    "unknown_sector": "Naməlum sektor",
    "non_numeric": "Qeyri-ədədi dəyər",
    "non_finite": "Sonlu olmayan dəyər (NaN/inf)",
    "unit_mismatch": "Uyğun gəlməyən metric/vahid",
    "out_of_range": "Etibarlı aralıqdan kənar dəyər",
}


def read_csv(filename):
    try:
        with open(filename, "r", encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))
    except FileNotFoundError:
        print("Fayl tapılmadı:", filename)
        return []


def read_raw_rows(filename):
    with open(filename, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        if next(reader, None) is None:
            return []
        return list(reader)


def to_float(value):
    try:
        number = float(value)
    except (ValueError, TypeError):
        return None
    return number if math.isfinite(number) else None


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def calculate_average(values):
    if not values:
        return None
    return sum(values) / len(values)


def save_json(data, filename):
    try:
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
    except OSError as error:
        print("Fayl yazılarkən xəta:", error)


def write_rows(filename, fields, rows):
    with open(filename, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def parse_date(text):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def clean_value(text):
    text = clean_text(text).replace(",", ".")
    if text.endswith("%"):
        text = text[:-1].strip()
    return float(text)


def validate_row(row):
    rec_id, ts, sensor_id, sector, metric, value, unit = (clean_text(c) for c in row)
    sector, metric = sector.upper(), metric.lower()
    if not rec_id or not sensor_id:
        return None, "empty_id"
    date = parse_date(ts)
    if date is None:
        return None, "bad_date"
    if sector not in RULES:
        return None, "unknown_sector"
    try:
        number = clean_value(value)
    except ValueError:
        return None, "non_numeric"
    if not math.isfinite(number):
        return None, "non_finite"
    exp_metric, exp_unit, low, high = RULES[sector]
    if metric != exp_metric or unit != exp_unit:
        return None, "unit_mismatch"
    if not low <= number <= high:
        return None, "out_of_range"
    return {
        "record_id": rec_id, "timestamp": date.strftime("%Y-%m-%d %H:%M"),
        "sensor_id": sensor_id, "sector_id": sector, "metric": metric,
        "value": number, "unit": unit,
    }, None


def clean_sensor_file(filename):
    rows = read_raw_rows(filename)
    valid, reasons, seen = [], Counter(), set()
    for row in rows:
        if not row or all(not c.strip() for c in row):
            reasons["empty_row"] += 1
            continue
        if len(row) != 7:
            reasons["wrong_columns"] += 1
            continue
        key = tuple(row)
        if key in seen:
            reasons["duplicate"] += 1
            continue
        seen.add(key)
        record, reason = validate_row(row)
        if reason:
            reasons[reason] += 1
        else:
            valid.append(record)
    return {"total": len(rows), "valid": valid, "reasons": reasons,
            "removed": len(rows) - len(valid)}


def sector_stats(records):
    stats = {}
    for sector, (metric, unit, _, _) in RULES.items():
        values = [r["value"] for r in records if r["sector_id"] == sector]
        stats[sector] = {
            "metric": metric, "unit": unit, "count": len(values),
            "min": min(values) if values else None,
            "max": max(values) if values else None,
            "mean": calculate_average(values),
        }
    return stats
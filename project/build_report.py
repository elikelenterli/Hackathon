import html

from data_utils import REASON_LABELS


def fmt(value, none_text="məlumat yoxdur"):
    return none_text if value is None else f"{value:.2f}"


def table(headers, rows):
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>" for row in rows
    )
    return f"<table><tr>{head}</tr>{body}</table>"


def build_result(team, quality, plan):
    def r2(x):
        return None if x is None else round(x, 2)

    return {
        "team": team,
        "valid": len(quality["valid"]),
        "removed": quality["removed"],
        "action_ids": plan["codes"],
        "energy_remaining": r2(plan["energy_after"]),
        "energy_percent": r2(plan["energy_percent_after"]),
        "consumption": r2(plan["consumption_after"]),
        "hours_remaining": r2(plan["energy_hours_after"]),
        "colony_hours": r2(plan["colony_hours_after"]),
        "mission_status": plan["status"],
    }


def priority_resource(resources):
    finite = [r for r in resources if r.remaining_hours() is not None]
    return min(finite, key=lambda r: r.remaining_hours()) if finite else None


def explanation(plan, first, target):
    parts = []
    if first:
        parts.append(f"Ən az qalan saatı olan resurs {first.resource} ({first.sector_id}) idi: "f"{fmt(first.remaining_hours())} saat, risk {first.risk_level()}.")
    parts.append(f"Seçilmiş tədbirlərlə enerji {fmt(plan['energy_after'])} kWh, istehlak "
            f"{fmt(plan['consumption_after'])} kWh/saat, enerji müddəti "
                f"{fmt(plan['energy_hours_after'], 'tükənmə yoxdur')} saat olur.")
    parts.append(f"Koloniya müddəti {fmt(plan['colony_hours_after'], 'tükənmə yoxdur')} saatdır; " f"hədəf ≥ {target} saat, status {plan['status']}.")
    parts.append("Həyat təminatı sistemləri söndürülmür; mənfi tərəflər yuxarıdakı cədvəldə göstərilib.")
    return "<p>" + "</p><p>".join(html.escape(p) for p in parts) + "</p>"


def build_html(ctx):
    q, plan, resources = ctx["quality"], ctx["plan"], ctx["resources"]
    first = priority_resource(resources)
    cards = [
        ("Əhali", ctx["population"]),
        ("Ən tez tükənən", first.resource if first else "yoxdur"),
        ("Energy (əvvəl, saat)", fmt(plan["energy_hours_before"], "tükənmə yoxdur")),
        ("Koloniya (sonra, saat)", fmt(plan["colony_hours_after"], "tükənmə yoxdur")),
    ]
    cards_html = "".join(
        f'<div class="card"><div>{html.escape(str(k))}</div><b>{html.escape(str(v))}</b></div>'
        for k, v in cards
    )
    quality_rows = [[REASON_LABELS[k], v] for k, v in sorted(q["reasons"].items(), key=lambda kv: -kv[1])]
    stats_rows = [[s, v["metric"], v["unit"], v["count"], fmt(v["min"]), fmt(v["max"]), fmt(v["mean"])] for s, v in ctx["stats"].items()]
    res_rows = [[r.resource, r.sector_id, f"{r.reserve_percent():.2f}%",
            fmt(r.remaining_hours(), "tükənmə yoxdur"), r.risk_level()] for r in resources]
    action_rows = [[s.action_id, s.name, f"{s.energy_add_kwh:.2f}", f"{s.saving_kwh_per_hour:.2f}", s.tradeoff]for s in plan["actions"]]
    before_after = [
        ["Enerji ehtiyatı (kWh)", fmt(plan["energy_before"]), fmt(plan["energy_after"])],
        ["Enerji (%)", fmt(plan["energy_before"] / ctx["energy_capacity"] * 100), fmt(plan["energy_percent_after"])],
        ["Xalis istehlak (kWh/saat)", fmt(plan["consumption_before"]), fmt(plan["consumption_after"])],
        ["Enerji müddəti (saat)", fmt(plan["energy_hours_before"], "tükənmə yoxdur"),  fmt(plan["energy_hours_after"], "tükənmə yoxdur")],
        ["Koloniya müddəti (saat)", fmt(plan["colony_hours_before"], "tükənmə yoxdur"), fmt(plan["colony_hours_after"], "tükənmə yoxdur")],
    ]
    css = """
    body { font-family: Arial, sans-serif; margin: 24px; background: #0f172a; color: #e2e8f0; }
    .cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 20px; }
    .card { background: #1e293b; padding: 14px; border-radius: 8px; }
    table { width: 100%; border-collapse: collapse; margin-bottom: 20px; background: #1e293b; }
    th, td { border: 1px solid #334155; padding: 8px; text-align: left; }
    th { background: #334155; }
    """
    summary = (f"Ümumi sətir: {q['total']} · Etibarlı: {len(q['valid'])} · Atılan: {q['removed']}")
    return f"""<!DOCTYPE html>
<html lang="az">
<head>
<meta charset="UTF-8">
<title>Missiya Hesabatı</title>
<style>{css}</style>
</head>
<body>
<h1>Koloniya Missiyası — Yekun Hesabat</h1>
<p>Komanda: {html.escape(ctx['team'])} · Status: <b>{html.escape(plan['status'])}</b></p>
<div class="cards">{cards_html}</div>
<h2>1. Data keyfiyyəti</h2>
<p>{html.escape(summary)}</p>
{table(["Atılma səbəbi", "Say"], quality_rows)}
<h2>2. Sensor analizi (sektor statistikası)</h2>
{table(["Sektor", "Metric", "Vahid", "Say", "Min", "Maks", "Orta"], stats_rows)}
<h2>3. Resurs analizi və risklər</h2>
{table(["Resurs", "Sektor", "Ehtiyat", "Qalan saat", "Risk"], res_rows)}
<h2>4. Seçilmiş tədbirlər ({html.escape(', '.join(plan['codes']))})</h2>
{table(["Kod", "Tədbir", "Əlavə kWh", "Qənaət kWh/saat", "Mənfi tərəf"], action_rows)}
<h2>5. Əvvəl / sonra</h2>
{table(["Göstərici", "Əvvəl", "Sonra"], before_after)}
<h2>6. Qərarın izahı</h2>
{explanation(plan, first, ctx['target'])}
</body>
</html>"""
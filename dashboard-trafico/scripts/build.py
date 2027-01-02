#!/usr/bin/env python3
"""Arma public/data.json a partir de raw/op.json, raw/lh.json y manual.json.

Uso: python3 -I scripts/build.py  (desde la carpeta dashboard-trafico)
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fecha(d):
    return f"{d.day} {MESES[d.month - 1]}"


def rango(a, b):
    if a == b:
        return fecha(a)
    if a.month == b.month:
        return f"{a.day}–{b.day} {MESES[b.month - 1]}"
    return f"{fecha(a)} – {fecha(b)}"


def pesos(n):
    return "$" + f"{round(n):,}".replace(",", ".")


def millones(n):
    return "$" + f"{n / 1e6:.2f}".replace(".", ",") + " M"


def num(n):
    return f"{round(n):,}".replace(",", ".")


def build_brand(raw, man):
    fetched = date.fromisoformat(raw["fetched"])
    end = fetched - timedelta(days=1)
    by_day = {d["date"]: d for d in raw["daily"]}

    def day(d):
        r = by_day.get(d.isoformat(), {})
        return int(r.get("spend") or 0), int(r.get("chats") or 0)

    def window(last, n):
        s = c = 0
        for i in range(n):
            sp, ch = day(last - timedelta(days=i))
            s += sp
            c += ch
        return s, c

    # Todo cuenta desde el 1 del mes en curso (mes de "ayer") hasta ayer
    start = end.replace(day=1)
    n = (end - start).days + 1
    mes = MESES_LARGOS[end.month - 1]
    days = []
    for i in range(n):
        d = start + timedelta(days=i)
        sp, ch = day(d)
        days.append([d.strftime("%m-%d"), sp, ch])

    s30, c30 = window(end, n)
    # Últimos 7 días sin salirse del mes: los primeros 6 días del mes la ventana es más corta
    n7 = min(7, n)
    ini7 = end - timedelta(days=n7 - 1)
    s7, c7 = window(end, n7)
    # Comparación solo dentro del mes: últimos 7 días vs los días anteriores del mes
    prev_end = end - timedelta(days=7)
    prev_n = (prev_end - start).days + 1
    sp7, cp7 = window(prev_end, prev_n) if prev_n > 0 else (0, 0)
    cpc30 = s30 / c30 if c30 else 0
    cpc7 = s7 / c7 if c7 else 0
    cpcp7 = sp7 / cp7 if cp7 else 0
    delta = (cpc7 / cpcp7 - 1) * 100 if cpcp7 and cpc7 else None

    # Presupuesto diario activo
    budget = []
    for b in raw.get("budgets", []):
        label_src = f'{b["campaign"]} {b.get("adset") or ""}'
        label = None
        for key, val in man.get("budget_labels", {}).items():
            if key.lower() in label_src.lower():
                label = val
                break
        if not label:
            label = (b.get("adset") or b["campaign"]).replace("Scaleum", "").strip(" -")
        hot = any(t.lower() in label.lower() for t in man.get("budget_test", []))
        budget.append([label, int(b["daily_budget"]), 1 if hot else 0])
    budget.sort(key=lambda r: -r[1])
    total_budget = sum(r[1] for r in budget)

    k = [
        [millones(s30), f"Inversión {mes} (1–{end.day})"],
        [num(c30), f"Chats {mes}"],
        [pesos(cpc30), f"Costo por chat {mes}"],
    ]
    if delta is None:
        k.append([pesos(cpc7), f"Costo por chat {rango(ini7, end)}"])
    else:
        k.append([pesos(cpc7), f"Costo por chat {rango(ini7, end)}",
                  f"{'+' if delta >= 0 else '−'}{abs(round(delta))} % vs {rango(start, prev_end)}",
                  "up" if delta >= 0 else "dn"])
    k.append([pesos(total_budget), "Presupuesto diario activo hoy"])

    # Semanas del mes: bloques de 7 días desde el 1
    weeks = []
    a = start
    while a <= end:
        z = min(a + timedelta(days=6), end)
        s, c = window(z, (z - a).days + 1)
        weeks.append([rango(a, z), s, c])
        a = z + timedelta(days=1)

    # Anuncios: los de mayor gasto con chats, ordenados por costo por chat
    ads = []
    activos_cpc = []
    for a in raw.get("ads", []):
        if not a.get("chats"):
            continue
        cpc = a["spend"] / a["chats"]
        activo = a.get("status") == "ACTIVE"
        name = a["name"] + ("" if activo else " (apagado)")
        ads.append([name, round(cpc), 0 if activo else 1])
    ads.sort(key=lambda r: r[1])
    ads = ads[:8]

    lead = (f"{num(c30)} chats en lo que va de {mes} a {pesos(cpc30)} cada uno. "
            f"Esta semana el chat costó {pesos(cpc7)}")
    if delta is not None:
        lead += f", {'más caro' if delta >= 0 else 'más barato'} que en el periodo {rango(start, prev_end)} ({'+' if delta >= 0 else '−'}{abs(round(delta))} %)."
    else:
        lead += "."
    if man.get("nota"):
        lead += " " + man["nota"]

    w1 = days[:7]
    trend = (f"La línea es el costo por chat promedio de 7 días. Hoy va en {pesos(cpc7)}; "
             f"la primera semana de {mes} iba en {pesos(sum(x[1] for x in w1) / max(1, sum(x[2] for x in w1)))}.")

    return {
        "name": man["name"],
        "lead": lead,
        "k": k,
        "trend": trend,
        "days": days,
        "marks": [[m[0][5:], m[1]] for m in man.get("marks", [])],
        "fnote": man.get("funnel_note", ""),
        "funnel": man.get("funnel", []),
        "bnote": f"{pesos(total_budget)} al día en lo que está prendido hoy. Rosa: pruebas.",
        "budget": budget,
        "weeks": weeks,
        "ads_note": f"Costo por chat, {rango(start, end)}. Rosa: anuncios ya apagados.",
        "ads": ads,
        "until": end.isoformat(),
    }


def main():
    man = json.loads((ROOT / "manual.json").read_text(encoding="utf-8"))
    out = {"titulo": man.get("titulo", "")}
    for key in ("op", "lh"):
        raw = json.loads((ROOT / "raw" / f"{key}.json").read_text(encoding="utf-8"))
        out[key] = build_brand(raw, man[key])
    end = date.fromisoformat(out["op"]["until"])
    fetched = end + timedelta(days=1)
    out["footer"] = (f"Datos de Meta Ads (cuentas Operate 24 /2 y Láser house) del 1 al {fecha(end)} de {end.year}, "
                     f"actualizados el {fecha(fetched)}. El tablero se actualiza solo cada mañana. "
                     f"El embudo sale del CRM y se actualiza a mano.")
    (ROOT / "public" / "data.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    # Versión de un solo archivo (para el artifact de Claude): datos incrustados
    page = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    blob = json.dumps(out, ensure_ascii=False).replace("</", "<\\/")
    page = page.replace("<script>", f"<script>window.__DATA__={blob};</script>\n<script>", 1)
    (ROOT / "dist").mkdir(exist_ok=True)
    (ROOT / "dist" / "tablero-un-archivo.html").write_text(page, encoding="utf-8")
    print("OK", out["op"]["k"][:4], out["lh"]["k"][:4], sep="\n")


if __name__ == "__main__":
    sys.exit(main())

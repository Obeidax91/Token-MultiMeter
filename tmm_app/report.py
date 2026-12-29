"""Bericht pro Messung / report per measurement:
bericht.html (report.html), ergebnis.png/.svg, rohdaten.json, messpunkte.csv
"""
import csv
import html
import json
import os
import time

from . import __version__
from .analysis import compare
from .i18n import lang, num, phase, t
from .systeminfo import short_hw

COLORS = ["#34D399", "#60A5FA", "#F59E0B", "#C084FC", "#F472B6", "#22D3EE", "#A3E635", "#FB923C"]
BG, CARD, LINE, TEXT, GREY = "#0B0F14", "#161D26", "#2A323D", "#F2F4F7", "#9AA4B2"


def color(i):
    return COLORS[i % len(COLORS)]


def out_dir(base=None):
    base = base or os.path.join(os.path.expanduser("~"), "TokenMultiMeter")
    d = os.path.join(base, time.strftime("%Y-%m-%d_%H-%M"))
    os.makedirs(d, exist_ok=True)
    return d


def fmt(v, unit, key="", cur="€"):
    """Zahl mit Einheit, passend zur Sprache."""
    if v is None:
        return "–"
    if key == "drop_pct" or unit == "drop":
        return f"−{num(v, 0)} %" if v >= 1 else t("st.stable")
    if unit == "cur" or key == "cost_mtok":
        return f"{num(v, 2 if v >= 0.1 else 3)} {cur}"
    d = {"tok_per_w": 2, "kwh_mtok": 2, "prefill_tps": 0, "max_temp": 0}.get(key, 0 if unit == "°C" else 1)
    return f"{num(v, d)} {unit}".strip()


# ---------------------------------------------------------------- SVG-Diagramme
def svg_lines(series, key, title, unit, w=860, h=260):
    pts_all = [(s["t"], s.get(key)) for _, _, ss in series for s in ss if s.get(key) is not None]
    if not pts_all:
        return f'<div class="empty">{html.escape(t("rep.not_measurable", what=title))}</div>'
    tmax = max(p[0] for p in pts_all) or 1
    vmax = max(p[1] for p in pts_all) * 1.1 or 1
    L, R, T, B = 52, 16, 36, 30
    X = lambda x: L + (w - L - R) * x / tmax
    Y = lambda v: T + (h - T - B) * (1 - v / vmax)
    out = [f'<svg viewBox="0 0 {w} {h}" class="chart"><text x="{L}" y="22" class="ct">{html.escape(title)}</text>']
    for i in range(5):
        v = vmax * i / 4
        out.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>'
                   f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" class="ax" text-anchor="end">{v:.0f}</text>')
    out.append(f'<text x="{w - R}" y="{h - 8}" class="ax" text-anchor="end">{t("rep.time")} · {unit}</text>')
    for name, col, ss in series:
        p = [(X(s["t"]), Y(s[key])) for s in ss if s.get(key) is not None]
        if p:
            d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in p)
            out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.2"/>')
    out.append("</svg>")
    return "".join(out)


def svg_bars(summaries, w=860, h=240):
    runs = [s.get("sustained_tps") for s in summaries]
    if not any(runs):
        return ""
    n = max(len(r or []) for r in runs)
    vmax = max(max(r) for r in runs if r) * 1.15
    L, T, B = 52, 36, 34
    gw = (w - L - 16) / n
    bw = gw * 0.7 / len(summaries)
    out = [f'<svg viewBox="0 0 {w} {h}" class="chart"><text x="{L}" y="22" class="ct">{t("rep.c_sustained")}</text>']
    for i in range(n):
        out.append(f'<text x="{L + gw * i + gw / 2:.0f}" y="{h - 10}" class="ax" text-anchor="middle">{t("rep.run", n=i + 1)}</text>')
        for j, r in enumerate(runs):
            if r and i < len(r):
                bh = (h - T - B) * r[i] / vmax
                x = L + gw * i + gw * 0.15 + j * bw
                out.append(f'<rect x="{x:.1f}" y="{h - B - bh:.1f}" width="{max(bw - 3, 2):.1f}" height="{bh:.1f}" rx="3" fill="{color(j)}"/>'
                           f'<text x="{x + bw / 2:.1f}" y="{h - B - bh - 5:.1f}" class="ax" text-anchor="middle">{num(r[i])}</text>')
    out.append("</svg>")
    return "".join(out)


CSS = f"""
body{{background:{BG};color:{TEXT};font-family:Inter,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;padding:32px}}
.wrap{{max-width:920px;margin:auto}} h1{{font-size:32px;margin:0 0 4px}} h2{{font-size:20px;margin:36px 0 12px}}
.brand{{color:#22E4FF;font-weight:700;letter-spacing:2px;font-size:13px;margin-bottom:8px}}
.sub{{color:{GREY};margin-bottom:24px}} .card{{background:{CARD};border:1px solid {LINE};border-radius:14px;padding:18px 22px;margin:12px 0}}
.devs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
.dev b{{font-size:18px}} .dev div{{color:{GREY};font-size:14px;margin-top:4px}}
table{{width:100%;border-collapse:collapse}} th{{text-align:left;color:{GREY};font-size:13px;font-weight:600;padding:8px}}
td{{padding:10px 8px;border-top:1px solid {LINE}}} td.v{{font-weight:700}} .best{{color:#34D399}}
.note{{padding:6px 0}} .ok{{color:#34D399}} .warn{{color:#F59E0B}} .error{{color:#F87171}} .info{{color:{GREY}}}
.chart{{width:100%;background:{CARD};border:1px solid {LINE};border-radius:14px;margin:10px 0}}
.ct{{fill:{TEXT};font-size:15px;font-weight:700}} .ax{{fill:{GREY};font-size:11px}} .grid{{stroke:{LINE}}}
.legend span{{display:inline-block;margin-right:18px;color:{GREY}}} .legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
.empty{{color:{GREY};padding:14px;background:{CARD};border-radius:14px;margin:10px 0}}
.foot{{color:{GREY};font-size:12px;margin-top:40px}} .fazit{{font-size:17px;line-height:1.6}} .small{{color:{GREY};font-size:13px;margin-top:8px}}
@media print{{body{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}
"""


def fazit(summaries, rows, cur):
    if len(summaries) < 2:
        s = summaries[0]
        txt = t("rep.single", name=html.escape(s["name"]), tps=fmt(s.get("gen_tps"), "tok/s"))
        if s.get("answer_w"):
            txt += " " + t("rep.single_w", w=fmt(s["answer_w"], "W"))
        txt += "."
        if s.get("drop_pct") is not None:
            txt += " " + t("rep.single_drop", d=fmt(s["drop_pct"], "%", "drop_pct"))
        if s.get("cost_mtok") is not None:
            txt += f" {t('m.cost_mtok')}: <b>{fmt(s['cost_mtok'], 'cur', cur=cur)}</b>."
        return txt
    lines = [f"{r['label']}: <b>{html.escape(summaries[r['best']]['name'])}</b>" for r in rows if r["best"] is not None]
    return t("rep.better") + " " + " · ".join(lines) + "." if lines else t("rep.too_little")


def write_report(summaries, fair_notes, plan, folder=None, cost_cfg=None):
    folder = folder or out_dir()
    cost_cfg = cost_cfg or {}
    cur = cost_cfg.get("currency", "€")
    rows = compare(summaries, cost_cfg.get("mode", "total"))
    names = [s["name"] for s in summaries]
    series = [(s["name"], color(i), s["samples"]) for i, s in enumerate(summaries)]
    head = lambda: "".join(f"<th style='color:{color(i)}'>{html.escape(n)}</th>" for i, n in enumerate(names))

    h = [f"<!DOCTYPE html><html lang='{lang()}'><head><meta charset='utf-8'><title>{t('rep.title')}</title>"
         f"<meta name='viewport' content='width=device-width'><style>{CSS}</style></head><body><div class='wrap'>"
         f"<div class='brand'>TOKENMULTIMETER</div><h1>{' vs '.join(html.escape(n) for n in names)}</h1>"
         f"<div class='sub'>{t('rep.sub', model=html.escape(plan['model']), ctx=plan['num_ctx'], date=time.strftime('%d.%m.%Y %H:%M'))}</div>"
         f"<div class='card fazit'>{fazit(summaries, rows, cur)}</div><h2>{t('rep.devices')}</h2><div class='devs'>"]
    for i, s in enumerate(summaries):
        d = s["device"]
        h.append(f"<div class='card dev' style='border-left:5px solid {color(i)}'><b>{html.escape(s['name'])}</b>"
                 f"<div>{html.escape(short_hw(d))}</div><div>{html.escape(d.get('os', ''))} · Ollama {html.escape(str(d.get('ollama_version')))}</div>"
                 f"<div>{t('rep.measured_by')}: {html.escape(d.get('sensor', '–'))}</div></div>")
    h.append(f"</div><h2>{t('rep.fairness')}</h2><div class='card'>")
    for level, msg in fair_notes:
        h.append(f"<div class='note {level}'>{'✓' if level == 'ok' else '•'} {html.escape(msg)}</div>")
    for s in summaries:
        for w in s.get("warnings", []):
            h.append(f"<div class='note warn'>• {html.escape(s['name'])}: {html.escape(w)}</div>")
    h.append(f"</div><h2>{t('rep.results')}</h2><div class='card'><table><tr><th>{t('compare.metric')}</th>{head()}</tr>")
    for r in rows:
        if all(v is None for v in r["values"]):
            continue
        h.append(f"<tr><td>{r['label']}</td>")
        for i, v in enumerate(r["values"]):
            h.append(f"<td class='v{' best' if r['best'] == i else ''}'>{fmt(v, r['unit'], r['key'], cur)}</td>")
        h.append("</tr>")
    h.append("</table></div>")

    if any(s.get("costs") and s["costs"].get("kwh") for s in summaries):
        h.append(f"<h2>{t('rep.costs')}</h2><div class='card'><table><tr><th></th>{head()}</tr>")
        for key, label in (("kwh", t("rep.cost_energy")), ("power", t("rep.cost_power")),
                           ("hw", t("rep.cost_hw")), ("total", t("rep.cost_total"))):
            h.append(f"<tr><td>{label}</td>")
            for s in summaries:
                v = (s.get("costs") or {}).get(key)
                h.append(f"<td class='v'>{fmt(v, 'kWh', 'kwh_mtok') if key == 'kwh' else fmt(v, 'cur', cur=cur)}</td>")
            h.append("</tr>")
        if cost_cfg.get("cloud"):
            h.append(f"<tr><td>{t('rep.cost_cloud')}</td>" + "".join(
                f"<td class='v'>{fmt(cost_cfg['cloud'], 'cur', cur=cur)}</td>" for _ in summaries) + "</tr>")
        h.append(f"</table><div class='small'>{t('rep.cost_note', price=num(cost_cfg.get('price') or 0, 2), cur=cur)}</div></div>")

    if any(s.get("power") for s in summaries):
        h.append(f"<h2>{t('rep.power3')}</h2><div class='card'><table><tr><th>{t('rep.state')}</th>{head()}</tr>")
        for ph in ("kein Modell", "geladen, wartet", "antwortet"):
            h.append(f"<tr><td>{phase(ph)}</td>")
            for s in summaries:
                p = s.get("power", {}).get(ph)
                h.append(f"<td class='v'>{fmt(p['avg'], 'W') + ' (max ' + fmt(p['max'], 'W') + ')' if p else '–'}</td>")
            h.append("</tr>")
        h.append("</table></div>")
    h.append(f"<h2>{t('rep.history')}</h2><div class='legend'>")
    h += [f"<span><i style='background:{color(i)}'></i>{html.escape(n)}</span>" for i, n in enumerate(names)]
    h.append("</div>")
    h.append(svg_lines(series, "tps", t("rep.c_tps"), "tok/s"))
    h.append(svg_lines(series, "power_w", t("rep.c_power"), "W"))
    h.append(svg_lines(series, "temp_c", t("rep.c_temp"), "°C"))
    h.append(svg_lines(series, "clock_mhz", t("rep.c_clock"), "MHz"))
    h.append(svg_bars(summaries))
    h.append(f"<div class='foot'>{t('rep.foot', v=__version__)}</div></div></body></html>")
    report_name = "bericht.html" if lang() == "de" else "report.html"
    with open(os.path.join(folder, report_name), "w", encoding="utf-8") as f:
        f.write("".join(h))

    raw = {"version": __version__, "plan": plan, "fairness": fair_notes, "costs": cost_cfg,
           "devices": [dict(s) for s in summaries]}
    with open(os.path.join(folder, "rohdaten.json" if lang() == "de" else "raw_data.json"), "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=1)
    cols = ["device", "t", "phase", "tps", "power_w", "cpu_power_w", "gpu_power_w", "temp_c",
            "clock_mhz", "util", "thermal", "ram_free_gb", "swap_used_gb"]
    sep, dec = (";", ",") if lang() == "de" else (",", ".")
    with open(os.path.join(folder, "messpunkte.csv" if lang() == "de" else "data_points.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=sep)
        w.writerow(cols)
        for s in summaries:
            for x in s["samples"]:
                w.writerow([s["name"]] + [str(x.get(c)).replace(".", dec) if isinstance(x.get(c), float)
                                          else x.get(c, "") for c in cols[1:]])
    write_card(summaries, rows, plan, folder, cur)
    return folder, report_name


# ---------------------------------------------------------------- Ergebniskarte
CARD_ORDER = ["short_tps", "prefill_tps", "drop_pct", "answer_w", "cost_mtok", "tok_per_w", "load_s", "max_temp"]


def write_card(summaries, rows, plan, folder, cur):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    W, H = 1080, 1080
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    def font(size, bold=False):
        for name in (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf", "Helvetica.ttc"] if bold
                     else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf", "Helvetica.ttc"]):
            for base in ("", "/Library/Fonts/", "/System/Library/Fonts/Supplemental/", "/System/Library/Fonts/",
                         "C:/Windows/Fonts/", "/usr/share/fonts/truetype/dejavu/"):
                try:
                    return ImageFont.truetype(base + name, size)
                except OSError:
                    pass
        return ImageFont.load_default()

    def fit(text, f_size, maxw, bold=True):
        while f_size > 14 and d.textlength(text, font=font(f_size, bold)) > maxw:
            f_size -= 2
        return font(f_size, bold)

    names = [s["name"] for s in summaries]
    d.text((70, 60), "TOKENMULTIMETER", fill="#22E4FF", font=font(24, True))
    title = " vs ".join(names) if len(names) <= 2 else t("rep.ranking")
    d.text((70, 100), title, fill=TEXT, font=fit(title, 54, 940))
    d.text((70, 175), t("rep.card_sub", model=plan["model"]), fill=GREY, font=font(26))
    by = {r["key"]: r for r in rows if any(v is not None for v in r["values"])}

    if len(summaries) <= 2:
        colx = [70, 560, 790] if len(summaries) > 1 else [70, 700]
        y = 260
        for i, n in enumerate(names):
            f = font(20, True)
            while d.textlength(n, font=f) > (225 if len(names) > 1 and i == 0 else 300) and " " in n:
                n = n.rsplit(" ", 1)[0]
            d.text((colx[i + 1], y - 24), n, fill=color(i), font=f)
        y += 20
        for key in [k for k in CARD_ORDER if k in by][:6]:
            r = by[key]
            y += 102
            d.rounded_rectangle((60, y - 70, W - 60, y + 26), 20, fill=CARD)
            d.text((95, y - 40), r["label"], fill=GREY, font=fit(r["label"], 26, 420 if len(names) > 1 else 560, False))
            for i, v in enumerate(r["values"]):
                txt = fmt(v, r["unit"], r["key"], cur)
                d.text((colx[i + 1], y - 46), txt, fill=color(i) if r["best"] == i else TEXT,
                       font=fit(txt, 34, (W - 80 - colx[-1]) if len(names) > 1 else 300))
    else:  # Rangliste nach Antworttempo
        order = sorted(range(len(summaries)), key=lambda i: -(summaries[i].get("gen_tps") or 0))
        y = 250
        for rank, i in enumerate(order[:7]):
            s = summaries[i]
            d.rounded_rectangle((60, y, W - 60, y + 100), 20, fill=CARD)
            d.text((90, y + 28), f"{rank + 1}.", fill=color(i), font=font(36, True))
            d.text((160, y + 18), s["name"], fill=TEXT, font=fit(s["name"], 30, 460))
            sub = fmt(s.get("answer_w"), "W") + " · " + fmt(s.get("cost_mtok"), "cur", cur=cur)
            d.text((160, y + 58), sub, fill=GREY, font=font(22))
            d.text((W - 90, y + 30), fmt(s.get("gen_tps"), "tok/s"), fill=color(i), font=font(34, True), anchor="ra")
            y += 112
    d.text((70, H - 80), t("rep.card_foot"), fill=GREY, font=font(20))
    img.save(os.path.join(folder, "ergebnis.png" if lang() == "de" else "result.png"))

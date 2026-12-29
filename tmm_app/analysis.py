"""Auswertung, Kosten pro Token und Fairness-Prüfung / analysis, cost per token, fairness."""
from .i18n import t


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def summarize(events):
    """Kennzahlen eines Geräts aus seiner Ereignisliste."""
    info = next((e["device"] for e in events if e["type"] == "info"), {})
    results = {e["step"]: e["data"] for e in events if e["type"] == "result"}
    samples = [e for e in events if e["type"] == "sample"]
    s = {"name": info.get("display_name", "?"), "device": info, "results": results, "samples": samples}

    if "laden" in results:
        s["load_s"] = results["laden"]["load_s"]
    if "kurz" in results:
        s["short_tps"] = results["kurz"]["eval_tps"]
    if "lang" in results:
        s["prefill_tps"] = results["lang"]["prompt_tps"]
    if "dauerlast" in results:
        s["sustained_tps"] = [round(r["eval_tps"], 2) for r in results["dauerlast"]["runs"]]
        s["drop_pct"] = results["dauerlast"]["drop_pct"]
    gen = [results[k]["eval_tps"] for k in ("strom", "eigene") if k in results]
    gen += s.get("sustained_tps", [])[:1]
    if "short_tps" in s:
        gen.append(s["short_tps"])
    s["gen_tps"] = round(max(gen), 2) if gen else None

    power = {}
    for ph in ("kein Modell", "geladen, wartet", "antwortet"):
        vals = [x.get("power_w") for x in samples if x.get("phase") == ph and x.get("power_w") is not None]
        if vals:
            power[ph] = {"avg": round(_avg(vals), 1), "max": round(max(vals), 1)}
    s["power"] = power

    busy = [x for x in samples if x.get("tps")]
    watts = [x["power_w"] for x in busy if x.get("power_w")]
    tps = [x["tps"] for x in busy if x.get("power_w")] or [x["tps"] for x in busy]
    s["answer_w"] = round(_avg(watts), 1) if watts else (power.get("antwortet") or {}).get("avg")
    s["answer_tps"] = round(_avg(tps), 2) if tps else s.get("gen_tps")
    if s.get("answer_w") and s.get("answer_tps"):
        s["tok_per_w"] = round(s["answer_tps"] / s["answer_w"], 3)
        s["kwh_mtok"] = round(1e6 / s["tok_per_w"] / 3.6e6, 3)
    temps = [x.get("temp_c") for x in samples if x.get("temp_c") is not None]
    s["max_temp"] = max(temps) if temps else None
    clocks = [x.get("clock_mhz") for x in busy if x.get("clock_mhz")]
    if clocks:
        s["clock_start"], s["clock_min"] = clocks[0], min(clocks)
    thermal = [x.get("thermal") for x in samples if x.get("thermal")]
    if thermal:
        s["thermal"] = {k: thermal.count(k) for k in dict.fromkeys(thermal)}
    s["warnings"] = [e["msg"] for e in events if e["type"] == "log" and e.get("level") == "warn"]
    s["status"] = next((e["status"] for e in reversed(events) if e["type"] == "done"), "läuft")
    return s


def costs(s, price_kwh, device_cost=None):
    """Kosten pro 1 Mio. Token. device_cost: {"purchase", "years", "hours"} oder None."""
    out = {"power": None, "hw": None, "total": None, "kwh": s.get("kwh_mtok")}
    if s.get("kwh_mtok") is not None and price_kwh:
        out["power"] = s["kwh_mtok"] * price_kwh
    dc = device_cost or {}
    if dc.get("purchase") and dc.get("years") and dc.get("hours") and s.get("answer_tps"):
        per_hour = dc["purchase"] / (dc["years"] * 365 * dc["hours"])
        out["hw"] = per_hour * (1e6 / s["answer_tps"] / 3600)
    parts = [v for v in (out["power"], out["hw"]) if v is not None]
    out["total"] = sum(parts) if parts else None
    return out


def live_cost(watt, tps, price_kwh):
    if not (watt and tps and price_kwh):
        return None
    return watt / tps * 1e6 / 3.6e6 * price_kwh


# (Schlüssel, Einheit, größer ist besser)
METRICS = [
    ("load_s", "s", False), ("short_tps", "tok/s", True), ("prefill_tps", "tok/s", True),
    ("drop_pct", "%", False), ("answer_w", "W", False), ("tok_per_w", "", True),
    ("max_temp", "°C", False), ("kwh_mtok", "kWh", False), ("cost_mtok", "cur", False),
]


def apply_costs(summaries, price_kwh, device_costs):
    """Kosten für alle Geräte setzen. Haben nur manche einen Kaufpreis, wird fair nur der Strom verglichen."""
    for sm in summaries:
        sm["costs"] = costs(sm, price_kwh, (device_costs or {}).get(sm["name"]))
    has_hw = [sm["costs"]["hw"] is not None for sm in summaries]
    mixed = any(has_hw) and not all(has_hw)
    for sm in summaries:
        sm["cost_mtok"] = sm["costs"]["power"] if mixed else sm["costs"]["total"]
    return "power" if mixed else "total"


def compare(summaries, cost_mode="total"):
    rows = []
    for key, unit, higher in METRICS:
        vals = [s.get(key) for s in summaries]
        known = [(v, i) for i, v in enumerate(vals) if v is not None]
        best = None
        if len(known) == len(summaries) and len(known) > 1:
            best = (max if higher else min)(known)[1]
            hi, lo = max(v for v, _ in known), min(v for v, _ in known)
            if (key == "drop_pct" and hi - lo < 3) or (key != "drop_pct" and hi and (hi - lo) / abs(hi) < 0.03):
                best = None  # praktisch gleich
        label = t("m." + key)
        if key == "cost_mtok" and cost_mode == "power":
            label += f" ({t('cost.only_power')})"
        rows.append({"key": key, "label": label, "unit": unit, "values": vals, "best": best})
    return rows


def fairness(devices, model):
    """devices: Liste von describe()-Dicts. Gibt (ok, [(stufe, text)]) zurück."""
    notes, ok, digests = [], True, []
    for d in devices:
        name = d.get("display_name", "?")
        if d.get("ollama_error") or d.get("ollama_version") is None:
            notes.append(("error", t("f.no_ollama", name=name)))
            ok = False
            continue
        m = next((x for x in d.get("models", []) if x["name"] == model), None)
        if not m:
            notes.append(("error", t("f.model_missing", name=name, model=model)))
            ok = False
        else:
            digests.append(m["digest"])
        if (d.get("swap_used_gb") or 0) > 0.5:
            notes.append(("warn", t("f.swap", name=name, gb=d["swap_used_gb"])))
        if (d.get("cpu_load") or 0) > 0.6:
            notes.append(("warn", t("f.busy", name=name)))
        if not d.get("measures"):
            notes.append(("info", t("f.no_sensor", name=name)))
    if len(set(digests)) > 1:
        notes.append(("error", t("f.not_identical")))
        ok = False
    from . import __version__
    same = lambda v: v.split(".")[:2] == __version__.split(".")[:2]  # 0.2.x untereinander kompatibel
    old = [d.get("display_name", "?") for d in devices if not same(d.get("app_version", "0"))]
    if old:
        notes.append(("warn", t("f.tm_versions", names=", ".join(old), v=__version__)))
    versions = {d.get("ollama_version") for d in devices if d.get("ollama_version")}
    if len(versions) > 1:
        notes.append(("warn", t("f.versions", v=", ".join(sorted(versions)))))
    if ok and not [n for n in notes if n[0] == "warn"]:
        notes.append(("ok", t("f.ok")))
    return ok, notes

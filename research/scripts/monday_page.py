"""Build monday.html (GitHub Pages) from research/monday/export/*.json. Run after monday_analysis/export/appts."""
import json, re
E = "research/monday/export"
L = lambda n: json.load(open(f"{E}/{n}.json"))["rows"]
dow, vol, mon, out, ttc, too = L("dow_index"), L("daily_volume"), L("monthly_index"), L("call_outcomes"), L("tod_calls"), L("tod_oc")
ph, ps, pg, ab, ib, hi = L("practice_hist"), L("practice_summary"), L("practice_groups"), L("after_bank_holiday"), L("oc_inbox"), L("history")
am, ash, aa = L("appts_monday"), L("appts_shares"), L("appts_area")
def D(m, d="Mon", f="pct_above"): return next(r for r in dow if r["measure"] == m and r["dow"] == d)[f]
def V(m): return next(r for r in vol if r["measure"] == m and r["dow"] == "Mon")["per_day"]
def A(m): return next(r for r in am if r["measure"] == m)
def O(d, f): return next(r for r in out if r["dow"] == d)[f]
def T(b, f): return next(r for r in ttc if r["band"] == b)[f]
pct = lambda v: f"{'+' if v >= 0 else '−'}{abs(round(v))}%"
x2 = lambda v: f"×{v:.2f}"
P = {r["measure"]: r for r in ps}
weeks_calls = D("inbound", f="n_weeks"); weeks_oc = D("oc_total", f="n_weeks")
lst = [r for r in pg if r["by"].startswith("list")]
DOWL = dict(Mon="Monday", Tue="Tuesday", Wed="Wednesday", Thu="Thursday", Fri="Friday")

# --- tables
def tr(cells, cls=""): return f'<tr{cls}>' + "".join(f'<td class="num">{c}</td>' if i else f"<td>{c}</td>" for i, c in enumerate(cells)) + "</tr>"
t_out = "".join(tr([DOWL[r["dow"]], f'{r["answered_pct"]:.1f}%', f'{r["ivr_pct"]:.1f}%', f'{r["abandoned_pct"]:.1f}%', f'{r["callback_pct"]:.1f}%'], ' class="key"' if r["dow"] == "Mon" else "") for r in out)
t_ash = "".join(tr([DOWL[r["dow"]], f'{r["same_day_pct"]:.1f}%', f'{r["gp_pct"]:.1f}%', f'{r["f2f_pct"]:.1f}%', f'{r["dna_pct"]:.1f}%'], ' class="key"' if r["dow"] == "Mon" else "") for r in ash)
import datetime as dt
fd = lambda s: dt.date.fromisoformat(s).strftime("%-d %b %Y")
f2 = lambda v: "—" if v is None else x2(v)
t_bh = "".join(tr([f'{r["what"]} ({fd(r["date"])})', f2(r["inbound"]), f2(r["answered"]), f2(r.get("oc_total"))]) for r in ab)
def rng(r):
    if r["by"].startswith("list"): return f'up to {r["hi"]:,.0f}' if r["quintile"] == 1 else f'{r["lo"]:,.0f}–{r["hi"]:,.0f}'
    if r["by"].startswith("OC"): return f'{r["lo"]*100:.0f}–{r["hi"]*100:.0f}%'
    return f'{r["lo"]:.1f}–{r["hi"]:.1f}'
byname = {"list size quintile": "List size", "IMD quintile (5 = most deprived)": "Deprivation (IMD 2025)", "OC share of contacts quintile": "Online share of contacts"}
t_grp = "".join(tr([f'{byname[r["by"]]} {r["quintile"]}', rng(r), f'{r["n"]:,}', x2(r["calls_mon_idx"]), f'{r["ans_gap_pp"]:+.1f}'.replace("-", "−"), x2(r["oc_mon_idx"]), f'{r["oc_share"]*100:.0f}%']) for r in pg)
t_hi = "".join(tr([dt.date.fromisoformat(r["month"] + "-01").strftime("%B %Y"), pct(r["pct_above"]), r["note"]]) for r in sorted(hi, key=lambda r: r["month"]))

# --- chart data (compact)
CH = dict(
  week={m: [round(D(m, d, "mean") * 100, 1) for d in ["Mon", "Tue", "Wed", "Thu", "Fri"]] for m in ["inbound", "answered", "oc_total"]},
  todc=dict(b=[r["band"] for r in ttc], mon=[r["Mon"] for r in ttc], tf=[r["Tue_Fri"] for r in ttc], am=[round(r["ans_rate_mon"], 1) for r in ttc], at=[round(r["ans_rate_tf"], 1) for r in ttc]),
  todo=dict(b=[r["band"] for r in too], mon=[r["Mon"] for r in too], tf=[r["Tue_Fri"] for r in too]),
  month={m: {r["month"]: round(r["pct_above"], 1) for r in mon if r["measure"] == m} for m in ["inbound", "answered", "oc_total", "calls_oc"]},
  inbox=[r["oc_waiting"] for r in ib],
  hist={k: [[r["bin_lo"], r["practices"]] for r in ph if r["measure"] == k] for k in ["Calls made", "Online consultations"]},
  gap=[[("up to " + f'{r["hi"]:,.0f}') if r["quintile"] == 1 else (f'{r["lo"]:,.0f}+' if r["quintile"] == 5 else f'{r["lo"]:,.0f}–{r["hi"]:,.0f}'), round(r["ans_gap_pp"], 1)] for r in lst],
  appts=[[r["measure"], r["group"], round(r["pct_above"], 1), round((r["lo"] - 1) * 100, 1), round((r["hi"] - 1) * 100, 1), round(r["mon_per_day"]), round(r["tf_per_day"])] for r in
         [A(k) for k in ["Online consultation requests", "Calls made", "Calls answered", "All appointments", "GP", "Other practice staff", "Face-to-face", "Telephone", "Booked same day", "GP, booked same day", "Booked 1–7 days before", "Booked 8+ days before", "Did not attend"]]],
)
S = dict(
  calls=pct(D("inbound")), ans=pct(D("answered")), oc=pct(D("oc_total")), all=pct(D("calls_oc")), abandon=pct(D("abandoned")), cb=pct(D("callback")),
  tue=pct(D("inbound", "Tue")), fri=pct(D("inbound", "Fri")), vcalls=f'{V("inbound")/1e6:.2f} million', vans=f'{V("answered")/1e6:.2f} million', voc=f'{V("oc_total"):,.0f}',
  r810=x2(T("08:00-09:59", "ratio")), a810m=f'{T("08:00-09:59", "ans_rate_mon"):.1f}%', a810t=f'{T("08:00-09:59", "ans_rate_tf"):.1f}%', r14=x2(T("14:00-15:59", "ratio")),
  ansmon=f'{O("Mon", "answered_pct"):.1f}%', ansfri=f'{O("Fri", "answered_pct"):.1f}%',
  inbox=x2(next(r for r in ib if r["dow"] == "Mon")["vs_tue_fri"]), monidx=x2(D("inbound", f="mean")),
  pn=f'{P["calls"]["practices"]:,}', pmed=x2(P["calls"]["median"]), p10=x2(P["calls"]["p10"]), p90=x2(P["calls"]["p90"]), pocm=x2(P["oc"]["median"]),
  plow=f'{P["calls"]["share_lower_monday"]:.0f}%', pgap=f'{P["calls"]["ans_gap_median"]:.1f}'.replace("-", "−"),
  gsmall=f'{lst[0]["ans_gap_pp"]:.1f}'.replace("-", "−"), gbig=f'{lst[-1]["ans_gap_pp"]:.1f}'.replace("-", "−"),
  ap=pct(A("All appointments")["pct_above"]), apcm=pct(A("Calls made")["pct_above"]), apca=pct(A("Calls answered")["pct_above"]), apoc=pct(A("Online consultation requests")["pct_above"]),
  apsd=pct(A("Booked same day")["pct_above"]), apgsd=pct(A("GP, booked same day")["pct_above"]), ap17=pct(A("Booked 1–7 days before")["pct_above"]), apgp=pct(A("GP")["pct_above"]),
  apmon=f'{A("All appointments")["mon_per_day"]/1e6:.2f} million', aptf=f'{A("All appointments")["tf_per_day"]/1e6:.2f} million',
  sdmon=f'{ash[0]["same_day_pct"]:.0f}%', areas=aa[0]["areas"], rcg=f'{aa[0]["r_calls_gap"]:.2f}'.replace("-", "−"), rsg=f'{aa[0]["r_sameday_gap"]:.2f}'.replace("-", "−"),
  wc=weeks_calls, wo=weeks_oc, hist24=pct(next(r for r in hi if r["month"] == "2024-06")["pct_above"]),
)
html = open("research/scripts/monday_page_template.html").read()
html = html.replace("/*__DATA__*/", "const CH=" + json.dumps(CH, separators=(",", ":")) + ";")
for k in ["t_out", "t_ash", "t_bh", "t_grp", "t_hi"]: html = html.replace("{{" + k + "}}", locals()[k])
html = re.sub(r"\{\{(\w+)\}\}", lambda m: str(S[m.group(1)]), html)
open("monday.html", "w").write(html); print("monday.html", len(html))

"""Build the group doc's figures from raw IMF/World Bank/UN Comtrade data so every chart is the team's own.

Writes PNGs (and the data behind each one as CSV) to the folder given as the first argument,
default figures/ in the repo. Run from anywhere: python3 scripts/doc_figures.py [out_dir]
"""
import csv
import json
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "figures")
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)

INK, MUTED, GRID = "#2a2016", "#5a4833", "#d8ccb0"
BLUE, GOLD, RUST, GREEN, RED, PURPLE, GREY = "#2D6A9E", "#E0A82E", "#C0702F", "#3F7D46", "#A8432E", "#8A5A8C", "#9A8A6A"
plt.rcParams.update({
    "font.family": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 10.5, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.titleweight": "bold",
    "axes.titlesize": 12, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linestyle": "--", "grid.linewidth": 0.6, "figure.dpi": 200, "savefig.dpi": 200,
})


def wb(name, iso="ARG"):
    """Year -> value for one country from a saved World Bank API response."""
    d = json.load(open(os.path.join(RAW, "wb", name), encoding="utf-8-sig"))
    rows = d[1] if isinstance(d, list) else d
    return {int(r["date"]): r["value"] for r in rows if r["countryiso3code"] == iso and r["value"] is not None}


def wb_all(name):
    d = json.load(open(os.path.join(RAW, "wb", name), encoding="utf-8-sig"))
    rows = d[1] if isinstance(d, list) else d
    out = {}
    for r in rows:
        if r["value"] is not None:
            out.setdefault(r["countryiso3code"], {})[int(r["date"])] = r["value"]
    return out


def save(fig, name, title, source, rows, header):
    fig.text(0.01, 0.012, "Source: " + source, fontsize=8.2, color=MUTED, ha="left", va="bottom", wrap=True)
    fig.savefig(os.path.join(OUT, name + ".png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    with open(os.path.join(OUT, "data", name + ".csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, "-", title)


def suptitle(fig, text, sub=None):
    """Title and optional subtitle stacked at the top-left, measured in inches so they never overlap."""
    from matplotlib.transforms import ScaledTranslation
    h = fig.get_size_inches()[1]
    fig.text(0.01, 1, text, fontsize=13.5, fontweight="bold", color=INK, ha="left", va="top",
             transform=fig.transFigure + ScaledTranslation(0, -0.06, fig.dpi_scale_trans))
    if sub:
        fig.text(0.01, 1, sub, fontsize=9.5, color=MUTED, ha="left", va="top",
                 transform=fig.transFigure + ScaledTranslation(0, -0.36, fig.dpi_scale_trans))
    fig._top = 1 - (0.68 if sub else 0.42) / h
    fig._bot = 0.42 / h


def layout(fig, extra_bottom=0.0):
    fig.tight_layout(rect=(0, fig._bot + extra_bottom, 1, fig._top))


bn = FuncFormatter(lambda v, _: f"{v:,.0f}")
pct = FuncFormatter(lambda v, _: f"{v:.0f}%")

# ---------------- Section 2: macro panels (replaces the Excel panels with readable units) ----------------
Y = list(range(2006, 2026))
gdp, ppp, pc, gr = (wb(f) for f in ["NY.GDP.MKTP.CD.json", "NY.GDP.MKTP.PP.CD.json", "NY.GDP.PCAP.CD.json", "NY.GDP.MKTP.KD.ZG.json"])
fig, ax = plt.subplots(2, 2, figsize=(10, 6.6))
specs = [(ax[0, 0], gdp, "GDP, current US$ billion", 1e9, BLUE), (ax[0, 1], ppp, "GDP at PPP, current international $ billion", 1e9, PURPLE),
         (ax[1, 0], pc, "GDP per person, current US$", 1, GOLD)]
for a, s, t, div, c in specs:
    a.plot(Y, [s[y] / div for y in Y], color=c, lw=2.2, marker="o", ms=3)
    a.set_title(t, loc="left", fontsize=10.5)
    a.yaxis.set_major_formatter(bn)
    a.set_ylim(bottom=0)
a = ax[1, 1]
a.bar(Y, [gr[y] for y in Y], color=[GREEN if gr[y] >= 0 else RED for y in Y], width=0.7)
a.axhline(0, color=MUTED, lw=0.8)
a.set_title("Real GDP growth, % per year", loc="left", fontsize=10.5)
a.yaxis.set_major_formatter(pct)
for a in ax.flat:
    a.set_xticks(range(2006, 2026, 4))
    a.set_xlabel("Year", fontsize=9)
suptitle(fig, "Argentina's macroeconomic indicators, 2006–2025")
layout(fig)
save(fig, "fig01_macro_indicators", "macro panels",
     "World Bank, World Development Indicators (NY.GDP.MKTP.CD, NY.GDP.MKTP.PP.CD, NY.GDP.PCAP.CD, NY.GDP.MKTP.KD.ZG). Chart by the team.",
     [[y, round(gdp[y] / 1e9, 2), round(ppp[y] / 1e9, 2), round(pc[y], 1), round(gr[y], 2)] for y in Y],
     ["year", "gdp_usd_bn", "gdp_ppp_intl_bn", "gdp_per_capita_usd", "real_growth_pct"])

# ---------------- Section 3: openness vs peers ----------------
op = wb_all("NE.TRD.GNFS.ZS.json")
series = [("ARG", "Argentina", BLUE, 3.0), ("CHL", "Chile", RUST, 1.6), ("MEX", "Mexico", PURPLE, 1.6),
          ("URY", "Uruguay", GREEN, 1.6), ("LCN", "Latin America & Caribbean", GREY, 1.6), ("BRA", "Brazil", GOLD, 1.6)]
Y = list(range(2005, 2026))
fig, a = plt.subplots(figsize=(9.5, 5.2))
rows = []
for iso, nm, c, lw in series:
    vals = [op[iso].get(y) for y in Y]
    a.plot(Y, vals, color=c, lw=lw, label=f"{nm} ({vals[-1]:.0f}%)")
for y in Y:
    rows.append([y] + [round(op[i].get(y, float("nan")), 1) for i, *_ in series])
a.set_ylabel("Exports + imports of goods and services, % of GDP")
a.set_ylim(0, 100)
a.set_xticks(range(2005, 2026, 5))
a.yaxis.set_major_formatter(pct)
a.set_xlabel("Year")
a.legend(frameon=False, fontsize=9, loc="upper left", ncol=2)
suptitle(fig, "Trade openness, Argentina and regional peers, 2005–2025", "Argentina is the least open of the six in 2025; the 2025 value is shown in brackets.")
layout(fig)
save(fig, "fig02_trade_openness", "openness", "World Bank WDI, NE.TRD.GNFS.ZS. Chart by the team.", rows, ["year"] + [s[0] for s in series])

# ---------------- Section 3: goods vs services balance ----------------
gx, gm, sx, sm = (wb(f) for f in ["BX.GSR.MRCH.CD.json", "BM.GSR.MRCH.CD.json", "BX.GSR.NFSV.CD.json", "BM.GSR.NFSV.CD.json"])
Y = list(range(2005, 2026))
gb = [(gx[y] - gm[y]) / 1e9 for y in Y]
sb = [(sx[y] - sm[y]) / 1e9 for y in Y]
fig, a = plt.subplots(figsize=(9.5, 5))
w = 0.4
a.bar([y - w / 2 for y in Y], gb, width=w, color=GOLD, label="Goods balance")
a.bar([y + w / 2 for y in Y], sb, width=w, color=RUST, label="Services balance")
a.axhline(0, color=MUTED, lw=0.9)
a.set_ylabel("US$ billion")
a.set_xlabel("Year")
a.legend(frameon=False)
suptitle(fig, "Goods and services trade balances, 2005–2025", "A goods surplus from farm exports, a services deficit every year; 2023 was the drought year.")
layout(fig)
save(fig, "fig03_goods_services_balance", "goods vs services",
     "IMF balance of payments data via World Bank WDI (BX.GSR.MRCH.CD, BM.GSR.MRCH.CD, BX.GSR.NFSV.CD, BM.GSR.NFSV.CD). Chart by the team.",
     [[y, round(g, 2), round(s_, 2)] for y, g, s_ in zip(Y, gb, sb)], ["year", "goods_balance_usd_bn", "services_balance_usd_bn"])

# ---------------- Section 3: 2025 goods balance vs peers (replaces the doc's table) ----------------
gxa, gma = wb_all("BX.GSR.MRCH.CD.json"), wb_all("BM.GSR.MRCH.CD.json")
peers = [("ARG", "Argentina"), ("BRA", "Brazil"), ("CHL", "Chile"), ("URY", "Uruguay")]
vals = [(gxa[i][2025] - gma[i][2025]) / 1e9 for i, _ in peers]
fig, a = plt.subplots(figsize=(8, 4.2))
bars = a.barh([n for _, n in peers][::-1], vals[::-1], color=[BLUE if i == "ARG" else GREY for i, _ in peers][::-1])
for b, v in zip(bars, vals[::-1]):
    a.text(v + 0.8, b.get_y() + b.get_height() / 2, f"+${v:.1f} bn", va="center", fontsize=10, color=INK)
a.set_xlabel("Goods trade balance, 2025, US$ billion")
a.set_xlim(0, max(vals) * 1.18)
a.grid(axis="y", visible=False)
suptitle(fig, "Goods trade balance, Argentina and neighbours, 2025")
layout(fig)
save(fig, "fig04_goods_balance_peers_2025", "peer balances", "IMF balance of payments data via World Bank WDI (BX.GSR.MRCH.CD minus BM.GSR.MRCH.CD). Chart by the team.",
     [[n, round(v, 2)] for (_, n), v in zip(peers, vals)], ["country", "goods_balance_2025_usd_bn"])

# ---------------- Section 3: export mix 2004 / 2014 / 2024 ----------------
groups = [("Food & farm (HS 01–24)", 1, 24, GREEN), ("Fuels & minerals (25–27)", 25, 27, "#3b3530"), ("Chemicals & plastics (28–40)", 28, 40, PURPLE),
          ("Metals & gold (71–83)", 71, 83, GOLD), ("Machinery & vehicles (84–89)", 84, 89, BLUE)]
comp, tots = {}, {}
for yr in (2004, 2014, 2024):
    d = [r for r in json.load(open(os.path.join(RAW, "comtrade", f"x2_{yr}.json")))["data"] if r["cmdCode"] != "TOTAL" and r["partnerCode"] == 0]
    tot = sum(r["primaryValue"] for r in d)
    sh = [100 * sum(r["primaryValue"] for r in d if a_ <= int(r["cmdCode"]) <= b_) / tot for _, a_, b_, _ in groups]
    comp[yr] = sh + [100 - sum(sh)]
    tots[yr] = tot / 1e9
names = [g[0] for g in groups] + ["Other, incl. confidential HS 99"]
cols = [g[3] for g in groups] + ["#b8ad94"]
fig, a = plt.subplots(figsize=(10, 3.9))
for i, yr in enumerate((2024, 2014, 2004)):
    left = 0
    for k, v in enumerate(comp[yr]):
        a.barh(i, v, left=left, color=cols[k], edgecolor="white", label=names[k] if i == 0 else None)
        if v >= 5:
            a.text(left + v / 2, i, f"{v:.1f}", ha="center", va="center", fontsize=9, color="white" if k not in (3, 5) else INK, fontweight="bold")
        left += v
    a.text(101, i, f"${tots[yr]:.1f} bn", va="center", fontsize=9.5, color=INK)
a.set_yticks([0, 1, 2], ["2024", "2014", "2004"])
a.set_xlim(0, 112)
a.set_xlabel("Share of goods exports, %")
a.grid(axis="y", visible=False)
a.legend(frameon=False, fontsize=8.5, ncol=3, loc="upper center", bbox_to_anchor=(0.45, -0.34))
suptitle(fig, "What Argentina exports, 2004, 2014 and 2024", "Share of goods exports by product group; total exports at right.")
layout(fig)
save(fig, "fig05_export_mix", "export mix", "UN Comtrade, exports reported by Argentina (HS chapters, grouped by the team). Chart by the team.",
     [[yr] + [round(v, 1) for v in comp[yr]] + [round(tots[yr], 1)] for yr in (2004, 2014, 2024)], ["year"] + names + ["total_usd_bn"])

# ---------------- Section 3: main partners 2024 ----------------
def partners(fname):
    d = json.load(open(os.path.join(RAW, "comtrade", fname)))["data"]
    tot = [r for r in d if r["partnerCode"] == 0][0]["primaryValue"]
    rows = sorted([(r["partnerDesc"].replace("Viet Nam", "Vietnam"), 100 * r["primaryValue"] / tot) for r in d if r["partnerCode"] != 0], key=lambda x: -x[1])
    return rows[:8], sum(s_ ** 2 for _, s_ in rows) / 1e4


xp, hx = partners("xpart_2024.json")
mp, hm = partners("mpart_2024.json")
fig, ax = plt.subplots(1, 2, figsize=(10, 4.4))
for a, rows, c, t, h in [(ax[0], xp, GOLD, "Exports to", hx), (ax[1], mp, BLUE, "Imports from", hm)]:
    a.barh([n for n, _ in rows][::-1], [v for _, v in rows][::-1], color=c)
    for i, (n, v) in enumerate(rows[::-1]):
        a.text(v + 0.4, i, f"{v:.1f}%", va="center", fontsize=9)
    a.set_title(f"{t} (Herfindahl index {h:.3f})", loc="left", fontsize=10.5)
    a.set_xlim(0, 27)
    a.set_xlabel("Share of Argentina's goods trade, 2024, %")
    a.grid(axis="y", visible=False)
suptitle(fig, "Argentina's main trading partners, 2024")
layout(fig)
save(fig, "fig06_trading_partners_2024", "partners", "UN Comtrade, 2024, reported by Argentina; Herfindahl index over all partners computed by the team. Chart by the team.",
     [["export", n, round(v, 2)] for n, v in xp] + [["import", n, round(v, 2)] for n, v in mp], ["flow", "partner", "share_pct"])

# ---------------- Section 4: trade balance and growth (replaces the MacroMicro chart) ----------------
lx, lm = wb("long_BX.GSR.MRCH.CD.json"), wb("long_BM.GSR.MRCH.CD.json")
Y = list(range(2000, 2026))
gx_g = [100 * (lx[y] / lx[y - 1] - 1) for y in Y]
gm_g = [100 * (lm[y] / lm[y - 1] - 1) for y in Y]
bal = [(lx[y] - lm[y]) / 1e9 for y in Y]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True, gridspec_kw={"height_ratios": [1.2, 1]})
a1.plot(Y, gx_g, color=BLUE, lw=2.2, marker="o", ms=3, label="Goods exports")
a1.plot(Y, gm_g, color=RED, lw=2.2, marker="o", ms=3, label="Goods imports")
a1.axhline(0, color=MUTED, lw=0.8)
a1.set_ylabel("Growth on previous year, %")
a1.yaxis.set_major_formatter(pct)
a1.legend(frameon=False, ncol=2, loc="upper right")
a1.set_title("Annual growth of goods exports and imports", loc="left", fontsize=10.5)
a2.bar(Y, bal, color=[GREEN if b_ >= 0 else RED for b_ in bal], width=0.7)
a2.axhline(0, color=MUTED, lw=0.8)
a2.set_ylabel("US$ billion")
a2.set_title("Goods trade balance (exports minus imports)", loc="left", fontsize=10.5)
a2.set_ylim(-10, 28)
a2.set_xlabel("Year")
for yr, txt in [(2002, "2002: imports collapse\nafter default"), (2023, "2023: drought"), (2024, "2024: record surplus")]:
    i = Y.index(yr)
    a2.annotate(txt, (yr, bal[i]), xytext=(0, 6 if bal[i] >= 0 else -24), textcoords="offset points", ha="center", fontsize=8.2, color=INK)
suptitle(fig, "Argentina's trade balance and trade growth, 2000–2025")
layout(fig)
save(fig, "fig07_trade_balance_growth", "trade balance & growth",
     "IMF balance of payments data via World Bank WDI (BX.GSR.MRCH.CD, BM.GSR.MRCH.CD); growth rates computed by the team. Chart by the team.",
     [[y, round(lx[y] / 1e9, 2), round(lm[y] / 1e9, 2), round(a_, 1), round(b_, 1), round(c_, 2)] for y, a_, b_, c_ in zip(Y, gx_g, gm_g, bal)],
     ["year", "goods_exports_usd_bn", "goods_imports_usd_bn", "export_growth_pct", "import_growth_pct", "goods_balance_usd_bn"])

# ---------------- Section 4: broad-sector RCA ----------------
rca = [("Agriculture", 52e9, 1.49e12, 0.598, 0.057, "10.49"), ("Crude oil", 3.49e9, 890e9, 0.0401, 0.0342, "1.173"),
       ("Plastics", 924.26e6, 1.1e12, 0.0106, 0.0423, "0.251")]  # Tom's rounded shares and results, as in the group doc
vals = [sa / sw for *_, sa, sw, _ in rca]
labs = [r[-1] for r in rca]
fig, a = plt.subplots(figsize=(9, 3.6))
for i, ((n, *_), v, lab) in enumerate(zip(rca[::-1], vals[::-1], labs[::-1])):
    a.barh(i, math.log10(v), color=GREEN if v >= 1 else RED, height=0.55)
    a.text(math.log10(v) + (0.03 if v >= 1 else -0.03), i, f"RCA = {lab}", va="center", ha="left" if v >= 1 else "right", fontsize=10, fontweight="bold")
a.set_yticks(range(3), [n for n, *_ in rca[::-1]])
ticks = [0.1, 0.25, 0.5, 1, 2, 5, 10, 20]
a.set_xticks([math.log10(t) for t in ticks], [str(t) for t in ticks])
a.set_xlim(math.log10(0.1), math.log10(25))
a.axvline(0, color=INK, lw=1.4)
a.set_xlabel("Revealed comparative advantage (log scale; 1 = neutral)")
a.grid(axis="y", visible=False)
suptitle(fig, "Revealed comparative advantage in three broad sectors, 2025", "Green: advantage (Argentina exports). Red: disadvantage (Argentina imports).")
layout(fig)
save(fig, "fig08_rca_broad_sectors", "broad RCA",
     "Team calculation (Tom, Section 4), RCA = (sector share of Argentina's exports) / (sector share of world exports). Argentina's 2025 goods exports: World Bank WDI; sector and world totals: WTO, UNCTAD, WITS.",
     [[n, x / 1e9, w_ / 1e9, sa, sw, lab] for n, x, w_, sa, sw, lab in rca], ["sector", "argentina_exports_usd_bn", "world_exports_usd_bn", "argentina_share", "world_share", "rca"])

# ---------------- Section 6: FDI inflows 1970-2025 (replaces the World Bank screenshot) ----------------
fdi = wb("long_BX.KLT.DINV.WD.GD.ZS.json")
Y = sorted(fdi)
fig, a = plt.subplots(figsize=(10, 4.8))
a.plot(Y, [fdi[y] for y in Y], color=BLUE, lw=2.2, marker="o", ms=2.6)
a.fill_between(Y, [fdi[y] for y in Y], color=BLUE, alpha=0.08)
a.set_ylabel("Net FDI inflows, % of GDP")
a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
a.set_xlabel("Year")
a.set_ylim(0, 9.5)
for yr, txt, dy in [(1999, "1999: Repsol buys YPF", 0.35), (2023, "2023: earnings trapped\nby currency controls", 0.4), (2025, "2025", -0.9)]:
    a.annotate(f"{txt} ({fdi[yr]:.1f}%)" if yr != 2025 else f"2025: {fdi[yr]:.1f}%", (yr, fdi[yr]), xytext=(yr - (9 if yr == 1999 else 4), fdi[yr] + dy + (0.4 if yr == 1999 else 0)),
                fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.7))
suptitle(fig, "Foreign direct investment, net inflows, 1970–2025")
layout(fig)
save(fig, "fig09_fdi_inflows", "FDI inflows",
     "IMF International Financial Statistics and balance of payments data via World Bank WDI (BX.KLT.DINV.WD.GD.ZS). Chart by the team.",
     [[y, round(fdi[y], 3)] for y in Y], ["year", "fdi_net_inflows_pct_gdp"])

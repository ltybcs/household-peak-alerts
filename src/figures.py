"""Figures for the manuscript -> figures/*.png. Run after run.py and analyze.py."""
import json, pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from common import *

FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
                     "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "axes.grid": True, "grid.alpha": 0.3, "grid.linewidth": 0.5, "figure.dpi": 200,
                     "savefig.bbox": "tight", "axes.spines.top": False, "axes.spines.right": False})
C = {"blue": "#1f4e79", "orange": "#c55a11", "green": "#548235", "red": "#b02418", "grey": "#7f7f7f", "purple": "#7030a0"}

R = json.load(open(RES / "main.json"))
RP = json.load(open(RES / "replay.json"))
A = json.load(open(RES / "analysis.json"))
AB = json.load(open(RES / "ablate.json"))
SENS = json.load(open(RES / "sens.json"))
SEEDS = json.load(open(RES / "seeds.json"))
c = pickle.load(open(RES / "main.pkl", "rb"))
p, on, el, te, tau = c["p"], c["onset"], c["elig"], c["S"]["test"], c["tau"]
ML = R["models"]["LightGBM forecast"]
thr_f1 = ML["f1"]["thr"]


def save(fig, name):
    fig.savefig(FIG / name)
    plt.close(fig)
    print("wrote", FIG / name)


# ---------------------------------------------------------------- Fig 1: alert timing schematic
def fig01():
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    t = np.arange(0, 12)
    load = np.array([1.2, 1.3, 1.25, 1.5, 1.9, 2.3, 2.45, 3.4, 3.5, 3.0, 2.1, 1.4])
    ax.step(t, load, where="post", color=C["blue"], lw=1.8, label="15-minute mean power")
    ax.fill_between(t, 0, load, step="post", color=C["blue"], alpha=0.08)
    ax.axhline(tau, color=C["red"], ls="--", lw=1.2)
    ax.text(0.1, tau + 0.08, f"peak level $\\tau$ = {tau:.2f} kW", color=C["red"], fontsize=8)
    alert_t = 4
    ax.add_patch(Rectangle((alert_t + 1, 0), 4, 3.95, facecolor=C["orange"], alpha=0.13, edgecolor=C["orange"], ls=":"))
    ax.annotate("alert sent at $t$;\ncovers $t{+}1 \\ldots t{+}4$", xy=(alert_t + 0.55, 3.6), xytext=(0.05, 3.45),
                fontsize=8, color=C["orange"], arrowprops=dict(arrowstyle="->", color=C["orange"], lw=1))
    onset_t = 7
    ax.annotate("", xy=(onset_t, 2.72), xytext=(alert_t + 1, 2.72), arrowprops=dict(arrowstyle="<->", color=C["green"], lw=1.2))
    ax.text((alert_t + 1 + onset_t) / 2, 2.80, "lead time = 30 min", ha="center", fontsize=8, color=C["green"])
    ax.plot([onset_t], [tau], marker="o", ms=4.5, color=C["green"], zorder=5)
    ax.text(onset_t - 0.15, 1.35, "peak onset: first interval\nabove $\\tau$ after 60 quiet minutes", fontsize=7.5, color=C["green"], ha="center")
    ax.annotate("", xy=(onset_t, 1.95), xytext=(onset_t, 1.62), arrowprops=dict(arrowstyle="->", color=C["green"], lw=0.9))
    ax.set_xlabel("15-minute interval")
    ax.set_ylabel("mean power (kW)")
    ax.set_xticks(t, [f"$t${'%+d' % (k - 4) if k != 4 else ''}" for k in t])
    ax.set_ylim(0, 4.15)
    ax.set_xlim(-0.2, 11.5)
    ax.legend(loc="upper right", frameon=False)
    save(fig, "fig01_alert_timing.png")


# ---------------------------------------------------------------- Fig 2: dataset overview
def fig02():
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.5))
    tr = p[p.index < pd.Timestamp("2009-01-01")].dropna()
    ax[0].hist(tr.values, bins=np.linspace(0, 7, 141), color=C["blue"], alpha=0.75)
    ax[0].axvline(tau, color=C["red"], ls="--", lw=1.2)
    ax[0].text(tau + 0.15, ax[0].get_ylim()[1] * 0.9, f"$\\tau$ = {tau:.2f} kW", color=C["red"], fontsize=8)
    ax[0].set_xlabel("15-minute mean power (kW)")
    ax[0].set_ylabel("number of intervals")
    ax[0].set_title("(a) Training period, 2007-2008")
    m = p.resample("MS").mean()
    ax[1].plot(m.index, m.values, color=C["blue"], lw=1.3)
    ax[1].axhline(tau, color=C["red"], ls="--", lw=1.2)
    for s, lab in (("2009-01-01", "validation"), ("2010-01-01", "test")):
        ax[1].axvline(pd.Timestamp(s), color=C["grey"], ls=":", lw=1)
        ax[1].text(pd.Timestamp(s), 0.35, " " + lab, fontsize=7, color=C["grey"])
    ax[1].set_ylabel("monthly mean power (kW)")
    ax[1].set_title("(b) Whole record, December 2006 - November 2010")
    ax[1].tick_params(axis="x", rotation=30)
    fig.tight_layout()
    save(fig, "fig02_dataset.png")


# ---------------------------------------------------------------- Fig 3: one test day
def fig03():
    s = c["scores"]["LightGBM forecast"]
    sent = notify(s, thr_f1, el & te)
    day = pd.Timestamp("2010-03-23")
    sl = (p.index >= day) & (p.index < day + pd.Timedelta(days=1))
    t = (p.index[sl] - day).total_seconds() / 3600
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    ax.plot(t, p[sl], color=C["blue"], lw=1.4, label="15-minute mean power")
    ax.axhline(tau, color=C["red"], ls="--", lw=1.1, label=f"peak level $\\tau$ = {tau:.2f} kW")
    ons = np.flatnonzero(on & te & sl)
    ax.plot((p.index[ons] - day).total_seconds() / 3600, p.values[ons], "o", ms=6, mfc="none", mec=C["green"], mew=1.6, label="peak onset")
    sen = [x for x in sent if sl[x]]
    ax.plot((p.index[sen] - day).total_seconds() / 3600, np.full(len(sen), 3.55), "v", ms=6, color=C["orange"], label="alert sent")
    for x in sen:
        ax.axvspan((p.index[x] - day).total_seconds() / 3600 + 0.25, (p.index[x] - day).total_seconds() / 3600 + 1.0,
                   color=C["orange"], alpha=0.12)
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 3))
    ax.set_ylim(0, 4.2)
    ax.set_xlabel("hour of 23 March 2010")
    ax.set_ylabel("mean power (kW)")
    ax.legend(loc="upper left", ncol=2, frameon=False, fontsize=7.5)
    save(fig, "fig03_test_day.png")


# ---------------------------------------------------------------- Fig 4: forecast error
def fig04():
    F = R["forecast"]
    hs = [15, 30, 45, 60]
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.5))
    for k, col, lab in (("Persistence", C["grey"], "Persistence"), ("Ridge", C["orange"], "Ridge"),
                        ("LightGBM mean", C["blue"], "LightGBM mean"), ("LightGBM q90", C["purple"], "LightGBM q90")):
        ax[0].plot(hs, F[k]["mae"], marker="o", ms=3.5, color=col, label=lab)
        ax[1].plot(hs, F[k]["bias_peak"], marker="o", ms=3.5, color=col, label=lab)
    ax[0].set_ylabel("MAE (kW)")
    ax[0].set_title("(a) Error over all test intervals")
    ax[1].set_ylabel("mean forecast minus load (kW)")
    ax[1].set_title("(b) Bias when the load is above $\\tau$")
    ax[1].axhline(0, color="k", lw=0.6)
    for a in ax:
        a.set_xlabel("horizon (minutes)")
        a.set_xticks(hs)
    ax[0].legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.tight_layout()
    save(fig, "fig04_forecast_error.png")


# ---------------------------------------------------------------- Fig 5: threshold trade-off
def fig05():
    s = c["scores"]["LightGBM forecast"]
    grid = np.unique(np.quantile(s[el & te], np.linspace(0.05, 0.999, 160)))
    rows = []
    for t in grid:
        e = event_eval(notify(s, t, el & te), on, te)
        rows.append((t, e["precision"], e["recall"], e["recall15"], e["per_day"]))
    D = pd.DataFrame(rows, columns=["thr", "P", "R", "R15", "per_day"])
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.5))
    ax[0].plot(D.thr, D.P, color=C["blue"], label="precision")
    ax[0].plot(D.thr, D.R, color=C["orange"], label="recall")
    ax[0].plot(D.thr, D.R15, color=C["green"], label="recall, 15+ min ahead")
    for x, lab in ((ML["fixed"]["thr"], "peak level"), (ML["budget"]["thr"], "2 alerts/day"), (thr_f1, "best F1"), (ML["lead"]["thr"], "best F1, 15+ min")):
        ax[0].axvline(x, color=C["grey"], ls=":", lw=0.8)
    ax[0].text(ML["fixed"]["thr"], 1.03, "level", fontsize=6.5, rotation=90, va="bottom", ha="right", color=C["grey"])
    ax[0].text(thr_f1, 1.03, "best F1", fontsize=6.5, rotation=90, va="bottom", ha="right", color=C["grey"])
    ax[0].text(ML["lead"]["thr"], 1.03, "15+ min", fontsize=6.5, rotation=90, va="bottom", ha="right", color=C["grey"])
    ax[0].set_xlabel("alert threshold on the forecast score (kW)")
    ax[0].set_ylabel("event-level score")
    ax[0].set_ylim(0, 1.32)
    ax[0].set_xlim(1.2, 4.2)
    ax[0].legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.92, fontsize=7.5, loc="lower right")
    ax[0].set_title("(a) Precision and recall on the test year")
    ax[1].plot(D.thr, D.per_day, color=C["purple"])
    ax[1].set_xlabel("alert threshold on the forecast score (kW)")
    ax[1].set_ylabel("alerts per day")
    ax[1].set_xlim(1.2, 4.2)
    ax[1].set_title("(b) Alert volume")
    fig.tight_layout()
    save(fig, "fig05_threshold_tradeoff.png")


# ---------------------------------------------------------------- Fig 6: model comparison with uncertainty
def fig06():
    order = ["Climatology", "Persistence", "MLP", "Ridge forecast", "Logistic",
             "LightGBM q90 forecast", "LightGBM classifier", "Lead-aware classifier", "LightGBM forecast"]
    lab = {"Climatology": "Climatology", "Persistence": "Persistence", "MLP": "MLP classifier",
           "Ridge forecast": "Ridge forecast", "Logistic": "Logistic regression",
           "LightGBM q90 forecast": "LightGBM q90 forecast", "LightGBM classifier": "LightGBM classifier",
           "Lead-aware classifier": "Lead-aware classifier", "LightGBM forecast": "LightGBM forecast"}
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.8))
    y = np.arange(len(order))
    for j, (met, title, xl) in enumerate((("f1", "(a) Event F1", "event F1"), ("recall15", "(b) Onsets flagged 15+ minutes ahead", "share of onsets"))):
        v = [A[f"{m}|f1"][met] for m in order]
        mean = [R["models"][m]["f1"][met] for m in order]
        col = [C["blue"] if m == "LightGBM forecast" else C["grey"] for m in order]
        ax[j].barh(y, mean, color=col, alpha=0.85, height=0.68)
        ax[j].errorbar(mean, y, xerr=[[m - lo for m, (lo, hi) in zip(mean, v)], [hi - m for m, (lo, hi) in zip(mean, v)]],
                       fmt="none", ecolor="k", elinewidth=0.9, capsize=2)
        for yy, mm, (lo, hi) in zip(y, mean, v):
            ax[j].text(hi + 0.015, yy, f"{mm:.3f}", va="center", fontsize=7)
        ax[j].set_yticks(y, [lab[m] for m in order] if j == 0 else [""] * len(order))
        ax[j].set_xlim(0, 0.95 if met == "f1" else 0.62)
        ax[j].set_xlabel(xl)
        ax[j].set_title(title)
        ax[j].invert_yaxis()
        ax[j].grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "fig06_model_comparison.png")


# ---------------------------------------------------------------- Fig 7: lead time distribution
def fig07():
    s = c["scores"]["LightGBM forecast"]
    e = event_eval(notify(s, thr_f1, el & te), on, te, detail=True)
    ld = pd.Series(e["lead"])
    cat = pd.Series(np.select([ld < 0, ld < 15, ld < 30, ld < 45], ["missed", "0 min", "15 min", "30 min"], "45 min"))
    cnt = cat.value_counts().reindex(["missed", "0 min", "15 min", "30 min", "45 min"]).fillna(0).astype(int)
    fig, ax = plt.subplots(figsize=(6.0, 2.3))
    cols = [C["red"], C["orange"], C["green"], C["green"], C["green"]]
    b = ax.bar(cnt.index, cnt.values, color=cols, alpha=0.85, width=0.62)
    tot = cnt.sum()
    for r, v in zip(b, cnt.values):
        ax.text(r.get_x() + r.get_width() / 2, v + 4, f"{v}\n({100*v/tot:.1f}%)", ha="center", fontsize=7.5)
    ax.set_ylabel("number of peak onsets")
    ax.set_xlabel("lead time of the first alert that covers the onset")
    ax.set_ylim(0, cnt.max() * 1.28)
    save(fig, "fig07_lead_distribution.png")


# ---------------------------------------------------------------- Fig 8: missed peaks
def fig08():
    s = c["scores"]["LightGBM forecast"]
    e = event_eval(notify(s, thr_f1, el & te), on, te, detail=True)
    v = p.values
    res = []
    for st, l in zip(e["ons"], e["lead"]):
        k = st
        while k < len(v) and v[k] > tau:
            k += 1
        res.append((l, v[st - 1], v[st] - v[st - 1], (k - st) * 15))
    D = pd.DataFrame(res, columns=["lead", "before", "jump", "dur"])
    D["group"] = np.select([D.lead < 0, D.lead < 15], ["missed", "0 min"], ">=15 min")
    groups = ["missed", "0 min", ">=15 min"]
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.5))
    bp1 = ax[0].boxplot([D.loc[D.group == g, "before"] for g in groups], patch_artist=True, widths=0.55,
                        medianprops=dict(color="k"), showfliers=False)
    bp2 = ax[1].boxplot([D.loc[D.group == g, "jump"] for g in groups], patch_artist=True, widths=0.55,
                        medianprops=dict(color="k"), showfliers=False)
    for bp, cols in ((bp1, [C["red"], C["orange"], C["green"]]), (bp2, [C["red"], C["orange"], C["green"]])):
        for patch, col in zip(bp["boxes"], cols):
            patch.set_facecolor(col)
            patch.set_alpha(0.7)
    for a, yl, tt in ((ax[0], "mean power before the onset (kW)", "(a) Load just before the peak"),
                      (ax[1], "rise into the first peak interval (kW)", "(b) Size of the jump")):
        a.set_xticks([1, 2, 3], ["missed", "flagged at\n0 min", "flagged\n15+ min"])
        a.set_ylabel(yl)
        a.set_title(tt)
    fig.tight_layout()
    save(fig, "fig08_missed_peaks.png")


# ---------------------------------------------------------------- Fig 9: feature importance
def fig09():
    imp = pd.Series(R["importance"]).sort_values(ascending=False).head(15).iloc[::-1]
    nice = {"plast": "last minute of interval", "pmax": "max minute of interval", "pstd": "std of interval",
            "lag0": "load, current interval", "lag1": "load, 1 interval back", "lag2": "load, 2 back", "lag3": "load, 3 back",
            "lag4": "load, 4 back (1 h)", "lag8": "load, 8 back (2 h)", "lag12": "load, 12 back (3 h)", "lag16": "load, 16 back (4 h)",
            "wk_mean_h4": "mean at this time, past 7 days", "wk_mean_h3": "mean, 45 min ahead, past 7 days",
            "wk_mean_h2": "mean, 30 min ahead, past 7 days", "wk_mean_h1": "mean, 15 min ahead, past 7 days",
            "max4": "max, last hour", "max16": "max, last 4 h", "max96": "max, last 24 h", "mean4": "mean, last hour",
            "mean16": "mean, last 4 h", "mean96": "mean, last day", "hour": "hour of day", "hour_sin": "hour (sine)",
            "hour_cos": "hour (cosine)", "doy_cos": "day of year (cosine)", "doy_sin": "day of year (sine)", "dow": "weekday",
            "weekend": "weekend", "ramp1": "change, last 15 min", "ramp4": "change, last hour",
            "s1": "sub-meter 1 (kitchen)", "s2": "sub-meter 2 (laundry)", "s3": "sub-meter 3 (water heater, AC)",
            "s1_m4": "sub-meter 1, 1 h mean", "s2_m4": "sub-meter 2, 1 h mean", "s3_m4": "sub-meter 3, 1 h mean",
            "q": "reactive power", "q_m4": "reactive power, 1 h mean", "v": "voltage", "v_m4": "voltage, 1 h mean",
            "d1_h4": "load, same time yesterday", "d7_h4": "load, same time last week"}
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    ax.barh([nice.get(k, k) for k in imp.index], imp.values / 1000, color=C["blue"], alpha=0.85)
    ax.set_xlabel("total gain (thousands)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig09_feature_importance.png")


# ---------------------------------------------------------------- Fig 10: ablation
def fig10():
    order = ["All features", "Without voltage and reactive power", "Without calendar", "Without previous days",
             "Without within-interval shape", "Without sub-meters", "Lagged load + calendar", "Lagged load only"]
    lab = ["all 51 features", "without voltage, reactive power", "without calendar", "without previous days",
           "without within-interval shape", "without sub-meters", "lagged load + calendar", "lagged load only"]
    f1 = [np.mean([x["f1"]["f1"] for x in AB[n]]) for n in order]
    f1s = [np.std([x["f1"]["f1"] for x in AB[n]]) for n in order]
    r15 = [np.mean([x["f1"]["recall15"] for x in AB[n]]) for n in order]
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.8))
    y = np.arange(len(order))
    for a, v, sd, xl, tt in ((ax[0], f1, f1s, "event F1", "(a) Event F1"), (ax[1], r15, [0] * len(order), "share of onsets flagged 15+ min ahead", "(b) Early warnings")):
        a.barh(y, v, xerr=sd if any(sd) else None, color=[C["blue"] if n == "All features" else C["grey"] for n in order], alpha=0.85, height=0.68, capsize=2)
        for yy, vv in zip(y, v):
            a.text(vv + 0.012, yy, f"{vv:.3f}", va="center", fontsize=7)
        a.set_yticks(y, lab if a is ax[0] else [""] * len(order))
        a.set_xlim(0, 0.8 if a is ax[0] else 0.42)
        a.set_xlabel(xl)
        a.set_title(tt)
        a.invert_yaxis()
        a.grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "fig10_ablation.png")


# ---------------------------------------------------------------- Fig 11: sensitivity
def fig11():
    fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.5))
    models = [("Persistence", "Persistence", C["grey"]), ("Logistic", "Logistic regression", C["orange"]), ("LightGBM classifier", "LightGBM classifier", C["blue"])]
    hk = [("q=0.90, H=30 min", "30 min"), ("q=0.90, H=60 min", "60 min (main)"), ("q=0.90, H=120 min", "120 min")]
    qk = [("q=0.85, H=60 min", "85th"), ("q=0.90, H=60 min", "90th (main)"), ("q=0.95, H=60 min", "95th")]
    w = 0.26
    for j, (keys, xl) in enumerate(((hk, "alert horizon $H$"), (qk, "peak quantile $q$"))):
        x = np.arange(len(keys))
        for i, (m, lab, col) in enumerate(models):
            v = [SENS[k][m]["f1"]["f1"] for k, _ in keys]
            ax[j].bar(x + (i - 1) * w, v, w, color=col, alpha=0.85, label=lab)
            for xx, vv in zip(x + (i - 1) * w, v):
                ax[j].text(xx, vv + 0.01, f"{vv:.2f}", ha="center", fontsize=6.2, rotation=90, va="bottom")
        ax[j].set_xticks(x, [l for _, l in keys])
        ax[j].set_xlabel(xl)
        ax[j].set_ylim(0, 0.9)
        ax[j].set_ylabel("event F1")
        ax[j].set_title("(a) Horizon" if j == 0 else "(b) Peak quantile")
    ax[0].legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.92, fontsize=7.5, loc="upper left")
    fig.tight_layout()
    save(fig, "fig11_sensitivity.png")


if __name__ == "__main__":
    fig01(); fig02(); fig03(); fig04(); fig05(); fig06(); fig07(); fig08(); fig09(); fig10(); fig11()
    print("figures done")

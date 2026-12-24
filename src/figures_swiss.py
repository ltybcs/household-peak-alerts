"""Figures for the Swiss second-dataset experiment -> figures/fig12..fig14."""
import json, pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import RES, FIG

plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
                     "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.grid": True,
                     "grid.alpha": 0.3, "grid.linewidth": 0.5, "figure.dpi": 200, "savefig.bbox": "tight",
                     "axes.spines.top": False, "axes.spines.right": False})
C = {"blue": "#1f4e79", "orange": "#c55a11", "green": "#548235", "red": "#b02418", "grey": "#7f7f7f", "purple": "#7030a0"}
SA = json.load(open(RES / "swiss.json"))
SB = json.load(open(RES / "swiss_noewh.json"))
PK = pickle.load(open(RES / "swiss.pkl", "rb"))


def save(fig, name):
    fig.savefig(FIG / name)
    plt.close(fig)
    print("wrote", name)


# ---------------------------------------------------------------- Fig 12: examples and house sizes
def fig12():
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.6))
    mid = "167251"
    c = PK[mid]
    p, sc, thr = c["p"], c["score"], c["thr"]
    sent = notify_local(sc, thr, c["elig"] & c["test"], 4)
    idx = c["index"].tz_convert("Europe/Zurich")
    # find a test day with an early alert (lead >= 15 min) and an onset
    on = c["onset"]
    best = None
    for d in pd.date_range("2024-07-01", "2024-12-30"):
        sl = np.asarray((idx.date == d.date()))
        sen = [t for t in sent if sl[t]]
        ons = np.flatnonzero(on & sl)
        for s0 in sen:
            for o0 in ons:
                lead = (o0 - s0 - 1) * 15
                if 15 <= lead <= 45 and (best is None or lead > best[0]):
                    best = (lead, d, s0, o0)
    if best is None:
        best = (0, pd.Timestamp("2024-10-15"), None, None)
    lead, day, s0, o0 = best
    sl = np.asarray((idx.date == day.date()))
    t = (idx[sl].hour + idx[sl].minute / 60).values
    ax[0].plot(t, p.values[sl], color=C["blue"], lw=1.4, label="15-minute mean power")
    ax[0].axhline(c["tau"], color=C["red"], ls="--", lw=1.1, label=f"peak level τ = {c['tau']:.2f} kW")
    ons = np.flatnonzero(on & sl)
    ax[0].plot(t[np.searchsorted(np.flatnonzero(sl), ons)], p.values[ons], "o", ms=6, mfc="none", mec=C["green"], mew=1.6, label="peak onset")
    sen = [x for x in sent if sl[x]]
    ax[0].plot(t[np.searchsorted(np.flatnonzero(sl), sen)], np.full(len(sen), p.values[sl].max() * 0.98), "v", ms=6, color=C["orange"], label="alert sent")
    ax[0].set_xlim(0, 24); ax[0].set_xticks(range(0, 25, 4))
    ax[0].set_xlabel(f"hour of {day.strftime('%d %B %Y')} (local time)")
    ax[0].set_ylabel("mean power (kW)")
    ax[0].set_ylim(0, max(p.values[sl].max() * 1.12, c["tau"] * 1.25))
    ax[0].legend(loc="upper left", frameon=False, fontsize=7)
    ax[0].set_title(f"(a) House {mid}, test day")
    # panel b: peak level and mean load per house, two groups
    rows = []
    for g, S, col in (("water heater", SA, C["blue"]), ("no water heater", SB, C["orange"])):
        for h in S["houses"].values():
            rows.append((g, h["info"]["tau"], h["info"]["mean_kw"]))
    D = pd.DataFrame(rows, columns=["group", "tau", "mean"])
    x = np.arange(10)
    for k, (g, col) in enumerate((("water heater", C["blue"]), ("no water heater", C["orange"]))):
        d = D[D.group == g].sort_values("tau")
        ax[1].bar(x + (k - 0.5) * 0.38, d["tau"], width=0.36, color=col, alpha=0.45, label=f"peak level τ, {g}")
        ax[1].bar(x + (k - 0.5) * 0.38, d["mean"], width=0.36, color=col, label=f"mean load, {g}")
    ax[1].set_xticks(x, [str(i + 1) for i in x])
    ax[1].set_xlabel("houses, sorted by peak level in each group")
    ax[1].set_ylabel("power (kW)")
    ax[1].legend(frameon=False, fontsize=6.5, loc="upper left")
    ax[1].set_title("(b) Peak level and mean load, test period")
    fig.tight_layout()
    save(fig, "fig12_swiss_houses.png")


def notify_local(score, thr, eligible, H=4):
    cand = np.flatnonzero(eligible & (score >= thr))
    sent, nxt = [], -1
    for t in cand:
        if t >= nxt:
            sent.append(t)
            nxt = t + H
    return np.asarray(sent, dtype=int)


# ---------------------------------------------------------------- Fig 13: per-house F1
def fig13():
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.6), sharey=True)
    series = (("LightGBM forecast", "f1", "LightGBM forecast", C["blue"]), ("LightGBM classifier", "f1", "LightGBM classifier", C["green"]),
              ("LightGBM forecast", "fixed", "LightGBM forecast, θ = τ", C["orange"]), ("Persistence", "f1", "Persistence", C["grey"]))
    for j, (S, title) in enumerate(((SA, "(a) With an electric water heater"), (SB, "(b) Without an electric water heater"))):
        ids = list(S["houses"])
        x = np.arange(len(ids))
        w = 0.2
        for i, (m, r, lab, col) in enumerate(series):
            v = [S["houses"][mid]["models"][m][r]["f1"] for mid in ids]
            ax[j].bar(x + (i - 1.5) * w, v, w, color=col, alpha=0.88, label=lab)
        ax[j].set_xticks(x, [str(i + 1) for i in x])
        ax[j].set_xlabel("house")
        ax[j].set_title(title)
        ax[j].set_ylim(0, 1)
    ax[0].set_ylabel("event F1, tuned thresholds on test")
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    save(fig, "fig13_swiss_f1.png")


# ---------------------------------------------------------------- Fig 14: pooled comparison
def fig14():
    NL = chr(10)
    rules = (('LightGBM forecast', 'fixed', 'FC'+NL+'θ = τ', C['blue']), ('LightGBM forecast', 'budget', 'FC'+NL+'≤2/day', C['blue']),
             ('LightGBM forecast', 'f1', 'FC'+NL+'best F1', C['blue']), ('LightGBM classifier', 'f1', 'LGBM'+NL+'clf.', C['green']),
             ('Lead-aware classifier', 'f1', 'Lead-'+NL+'aware clf.', C['purple']), ('Persistence', 'f1', 'Persist.'+NL+'', C['grey']))
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.9), sharey=True)
    mets = (("precision", "precision"), ("recall", "recall"), ("f1", "F1"), ("recall15", "15+ min"))
    for j, (S, title) in enumerate(((SA, "(a) With an electric water heater"), (SB, "(b) Without an electric water heater"))):
        P = S["pooled"]
        x = np.arange(len(rules))
        w = 0.2
        for k, (mk, lab) in enumerate(mets):
            v = [P[f"{m}|{r}"][mk] for m, r, _, _ in rules]
            ax[j].bar(x + (k - 1.5) * w, v, w, color=[C["blue"], C["orange"], C["green"], C["purple"]][k], alpha=0.85, label=lab)
        ax[j].set_xticks(x, [lab for _, _, lab, _ in rules], fontsize=6.5)
        ax[j].set_title(title)
        ax[j].set_ylim(0, 1)
    ax[0].set_ylabel("pooled score over ten houses")
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.10, 1, 1))
    save(fig, "fig14_swiss_models.png")


if __name__ == "__main__":
    fig12(); fig13(); fig14()
    print("swiss figures done")

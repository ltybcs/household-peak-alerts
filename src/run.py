"""Run one part of the study: python src/run.py main|replay|seeds|ablate|sens  -> results/<part>.json (+ .pkl)"""
import json, pickle, sys
import warnings
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from common import *
import models as M
warnings.filterwarnings("ignore")

RULES = ("f1", "lead", "budget")
KEEP = ("precision", "recall", "f1", "f1_lead", "precision15", "missed", "recall15", "recall30", "lead_mean",
        "lead_median", "per_day", "false_per_day", "n_sent", "n_onsets", "n_warned")
d = make_intervals(load_minutes())


def setup(fold="main", q=Q, H=H):
    p, S = d["p"], split_masks(d.index, fold, H)
    tau = float(p[d.index < FOLDS[fold][1]].quantile(q))
    Y, ok, z, armed, onset = make_targets(p, tau, H)
    return dict(p=p, S=S, tau=tau, Y=Y, ok=ok, z=z, armed=armed, onset=onset, elig=armed & ok, H=H, X=make_features(d))


def score_report(c, s, rules=RULES, fixed=None):
    S, el, te, H = c["S"], c["elig"], c["S"]["test"], c["H"]
    va = S["val"]
    out = dict(ap_val=average_precision_score(c["z"][el & va], s[el & va]),
               ap_test=average_precision_score(c["z"][el & te], s[el & te]),
               auc_test=roc_auc_score(c["z"][el & te], s[el & te]),
               ap_all=average_precision_score(c["z"][c["ok"] & te], s[c["ok"] & te]))
    for r in rules:
        th = pick_threshold(s, el & va, c["onset"], va, r, H=H)
        e = event_eval(notify(s, th, el & te, H), c["onset"], te, H)
        out[r] = dict(thr=float(th), **{k: float(e[k]) for k in KEEP})
    if fixed is not None:
        e = event_eval(notify(s, fixed, el & te, H), c["onset"], te, H)
        out["fixed"] = dict(thr=float(fixed), **{k: float(e[k]) for k in KEEP})
    return out


def lead_label(c):
    """Peak at least 15 minutes away: any exceedance in t+2..t+H."""
    return np.where(c["ok"], (c["Y"][:, 1:] > c["tau"]).any(1), False)


def main(fold):
    c = setup(fold)
    S, X, Y, ok, z = c["S"], c["X"], c["Y"], c["ok"], c["z"]
    tr, fit, stop, te = ok & S["train"], ok & S["fit"], ok & S["stop"], ok & S["test"]
    sc, fc, fixed = {}, {}, {}
    sc["Persistence"] = M.persistence(c["p"], Y)
    sc["Climatology"] = M.climatology(d.index, z, tr)
    fc["Persistence"] = np.repeat(c["p"].values[:, None], 4, 1)
    fc["Same time yesterday"] = X[[f"d1_h{h}" for h in range(1, 5)]].values
    fc["Weekly mean profile"] = X[[f"wk_mean_h{h}" for h in range(1, 5)]].values
    fc["Ridge"] = M.ridge_forecast(X, Y, tr)
    fc["LightGBM mean"], _ = M.lgb_forecast(X, Y, fit, stop)
    fc["LightGBM q90"], _ = M.lgb_forecast(X, Y, fit, stop, quantile=0.9)
    for k, n in (("Ridge", "Ridge forecast"), ("LightGBM mean", "LightGBM forecast"), ("LightGBM q90", "LightGBM q90 forecast")):
        sc[n] = fc[k].max(1); fixed[n] = c["tau"]
    sc["Logistic"] = M.logistic(X, z, tr); fixed["Logistic"] = 0.5
    sc["MLP"] = M.mlp(X, z, tr); fixed["MLP"] = 0.5
    sc["LightGBM classifier"], clf = M.lgb_classifier(X, z, fit, stop); fixed["LightGBM classifier"] = 0.5
    sc["Lead-aware classifier"], clf2 = M.lgb_classifier(X, lead_label(c), fit, stop); fixed["Lead-aware classifier"] = 0.5
    R = dict(tau=c["tau"], models={k: score_report(c, s, fixed=fixed.get(k)) for k, s in sc.items()}, splits={}, forecast={})
    for k, m in S.items():
        ons = c["onset"] & m
        R["splits"][k] = dict(start=str(d.index[m][0]), end=str(d.index[m][-1]), n=int(m.sum()), ok=int((ok & m).sum()),
            armed=int((c["elig"] & m).sum()), rate_all=float(z[ok & m].mean()), rate_armed=float(z[c["elig"] & m].mean()),
            onsets=int(ons.sum()), onsets_day=float(ons.sum() / m.sum() * 96), over=float((c["p"][m] > c["tau"]).mean()),
            missing=int(c["p"][m].isna().sum()), mean_kw=float(c["p"][m].mean()))
    both = te & ~np.isnan(np.column_stack(list(fc.values()))).any(1)
    R["n_forecast"] = int(both.sum())
    for k, F in fc.items():
        e = F[both] - Y[both]; hi = Y[both] > c["tau"]
        R["forecast"][k] = dict(mae=np.abs(e).mean(0).tolist(), rmse=np.sqrt((e**2).mean(0)).tolist(),
                                bias_peak=[float(e[hi[:, h], h].mean()) for h in range(4)])
    R["brier"] = {k: float(brier_score_loss(z[te], sc[k][te])) for k in ("Climatology", "Logistic", "MLP", "LightGBM classifier")}
    R["importance"] = dict(zip(X.columns, clf.feature_importance("gain").tolist()))
    json.dump(R, open(RES / f"{fold}.json", "w"), indent=1)
    pickle.dump(dict(scores=sc, forecasts=fc, **{k: c[k] for k in ("p", "S", "tau", "Y", "ok", "z", "armed", "onset", "elig")}),
                open(RES / f"{fold}.pkl", "wb"))


def seeds():
    c = setup(); ok, S = c["ok"], c["S"]; out = {}
    for s in range(5):
        out.setdefault("LightGBM classifier", []).append(score_report(c, M.lgb_classifier(c["X"], c["z"], ok & S["fit"], ok & S["stop"], s)[0]))
        out.setdefault("Lead-aware classifier", []).append(score_report(c, M.lgb_classifier(c["X"], lead_label(c), ok & S["fit"], ok & S["stop"], s)[0]))
        out.setdefault("MLP", []).append(score_report(c, M.mlp(c["X"], c["z"], ok & S["train"], s)))
        out.setdefault("LightGBM forecast", []).append(score_report(c, M.lgb_forecast(c["X"], c["Y"], ok & S["fit"], ok & S["stop"], seed=s)[0].max(1), fixed=c["tau"]))
    json.dump(out, open(RES / "seeds.json", "w"), indent=1)


def ablate():
    c = setup(); ok, S, X = c["ok"], c["S"], c["X"]; out = {}
    basic = [k for k in X if k.startswith("lag")]
    sets = {"All features": list(X), "Lagged load only": basic, "Lagged load + calendar": basic + GROUPS["calendar"]}
    for g, cols in GROUPS.items():
        sets["Without " + g] = [k for k in X if k not in cols]
    for n, cols in sets.items():
        out[n] = [score_report(c, M.lgb_classifier(X[cols], c["z"], ok & S["fit"], ok & S["stop"], s)[0]) for s in range(3)]
    json.dump(out, open(RES / "ablate.json", "w"), indent=1)


def sens():
    out = {}
    for q, h in ((.90, 4), (.85, 4), (.95, 4), (.90, 2), (.90, 8)):
        c = setup(q=q, H=h); ok, S = c["ok"], c["S"]
        row = {"tau": c["tau"], "rate": float(c["z"][c["elig"] & S["test"]].mean())}
        row["Persistence"] = score_report(c, c["p"].values)
        row["Logistic"] = score_report(c, M.logistic(c["X"], c["z"], ok & S["train"]))
        row["LightGBM classifier"] = score_report(c, M.lgb_classifier(c["X"], c["z"], ok & S["fit"], ok & S["stop"])[0])
        out[f"q={q:.2f}, H={h*15} min"] = row
    json.dump(out, open(RES / "sens.json", "w"), indent=1)


if __name__ == "__main__":
    part = sys.argv[1]
    {"main": lambda: main("main"), "replay": lambda: main("replay"), "seeds": seeds, "ablate": ablate, "sens": sens}[part]()

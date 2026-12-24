"""Second dataset: Swiss smart-meter load profiles (Kaiser et al., 2026).

Runs the same peak-alert protocol on 15-minute smart-meter data from several
single-family houses in the canton of Zurich (2023-2024).  The meters record
only active and reactive energy, so the feature set has no sub-meters, no
voltage and no within-interval shape: exactly the reduced setting that the
ablation study on the UCI data anticipates.

    python src/swiss.py            -> results/swiss.json, results/swiss.pkl
"""
import io, json, pickle, time, zipfile
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from common import ROOT, RES, STEP_MIN, Q, H, make_targets, notify, event_eval, pick_threshold
import models as M

ZIP = ROOT / "data" / "dataset.zip"
TZ = "Europe/Zurich"
SW_FOLDS = ("2023-09-01", "2024-01-01", "2024-07-01", "2025-01-01")   # es, tr, va, te (local dates)


def ts(x):
    """Local midnight in Zurich, expressed in UTC (the meter index is in UTC)."""
    return pd.Timestamp(x, tz=TZ).tz_convert("UTC")
N_HOUSES = 10
RULES = ("f1", "lead", "budget")
KEEP = ("precision", "recall", "f1", "f1_lead", "precision15", "missed", "recall15", "recall30", "lead_mean",
        "lead_median", "per_day", "false_per_day", "n_sent", "n_onsets", "n_warned")

FEATURES = {   # only what a main-meter-only household can observe
    "recent load": [f"lag{k}" for k in list(range(0, 9)) + [12, 16]] + ["ramp1", "ramp4"],
    "rolling load": [f"{a}{w}" for w in (4, 16, 96) for a in ("mean", "max")],
    "reactive power": ["q", "q_m4"],
    "previous days": [f"{a}_h{h}" for a in ("d1", "d7", "wk_mean") for h in range(1, 5)],
    "calendar": ["hour", "hour_sin", "hour_cos", "dow", "weekend", "doy_sin", "doy_cos"],
}
SW_GROUPS = {
    "calendar": ["hour", "hour_sin", "hour_cos", "dow", "weekend", "doy_sin", "doy_cos"],
    "reactive power": ["q", "q_m4"],
    "previous days": [c for c in FEATURES["previous days"]],
}


def swiss_features(d, step=STEP_MIN):
    """Features known at the end of interval t; d has columns p (kW) and q (kvar)."""
    day = 24 * 60 // step
    p = d["p"]
    f = {}
    for k in list(range(0, 9)) + [12, 16]:
        f[f"lag{k}"] = p.shift(k)
    f["ramp1"] = p - p.shift(1)
    f["ramp4"] = p - p.shift(4)
    for w in (4, 16, day):
        r = p.rolling(w, min_periods=w // 2)
        f[f"mean{w}"], f[f"max{w}"] = r.mean(), r.max()
    f["q"] = d["q"]
    f["q_m4"] = d["q"].rolling(4, min_periods=2).mean()
    for h in range(1, 5):
        same = [p.shift(day * k - h) for k in range(1, 8)]
        f[f"d1_h{h}"], f[f"d7_h{h}"] = same[0], same[6]
        f[f"wk_mean_h{h}"] = pd.concat(same, axis=1).mean(axis=1)
    idx = d.index.tz_convert(TZ) + pd.Timedelta(minutes=step)      # clock time when the forecast is issued
    hour = idx.hour + idx.minute / 60
    f["hour_sin"], f["hour_cos"] = np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24)
    f["hour"] = hour
    f["dow"] = idx.dayofweek
    f["weekend"] = (idx.dayofweek >= 5).astype(int)
    f["doy_sin"], f["doy_cos"] = np.sin(2 * np.pi * idx.dayofyear / 365.25), np.cos(2 * np.pi * idx.dayofyear / 365.25)
    return pd.DataFrame({k: np.asarray(v, dtype="float32") for k, v in f.items()}, index=d.index)


def split_masks_sw(index, Hh=H, step=STEP_MIN):
    es, tr, va, te = [ts(x) for x in SW_FOLDS]
    last = index + pd.Timedelta(minutes=step * Hh)
    return {"fit": np.asarray(last < es), "stop": np.asarray((index >= es) & (last < tr)),
            "train": np.asarray(last < tr), "val": np.asarray((index >= tr) & (last < va)),
            "test": np.asarray((index >= va) & (last < te))}


def load_meter(zf, mid):
    with zf.open(f"smart_meter_data/{mid}.csv") as fh:
        df = pd.read_csv(io.BytesIO(fh.read()), sep=";")
    df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
    col = lambda c: next(x for x in df.columns if x.endswith(c))
    idx = pd.to_datetime(df[col("timestamp_utc")], utc=True, format="mixed")
    h = STEP_MIN / 60
    out = pd.DataFrame({"p": (df[col("kWh_to_installation")] / h).values,
                        "inj": (df[col("kWh_to_grid")] / h).values,
                        "q": (df[col("kvarh_to_installation")] / h).values}, index=idx).astype("float64")
    out = out[~out.index.duplicated()]
    full = pd.date_range(ts("2023-01-01"), ts("2025-01-01") - pd.Timedelta(minutes=STEP_MIN), freq=f"{STEP_MIN}min")
    out = out.reindex(full)
    out.loc[out["p"] < 0, "p"] = np.nan
    return out


def read_metadata(zf):
    with zf.open("metadata.csv") as fh:
        md = pd.read_csv(io.BytesIO(fh.read()), sep=";")
    md.columns = [c.strip().lstrip("\ufeff") for c in md.columns]
    return md


def pick_houses(md, zf, k=N_HOUSES, ewh=None):
    """Single-family houses with a plain main meter, no PV, no pilot control and full records.

    ewh=True / False keeps houses with / without an electric water heater; None keeps both.
    """
    c = lambda name: next(x for x in md.columns if x.endswith(name))
    boolcol = lambda name: md[c(name)].astype(str).str.lower().isin(["true", "1", "yes"])
    ok = (md[c("installation_type")].astype(str).str.contains("single family|single-family", case=False, na=False)
          & ~boolcol("1_hp") & ~boolcol("1_hp-add") & ~boolcol("1_hp-wh") & ~boolcol("1_ev")
          & ~boolcol("1_storage_heating") & ~boolcol("1_direct_heating") & ~boolcol("1_change")
          & ~boolcol("2_wh_control") & ~boolcol("2_hp_control") & ~boolcol("2_ev_control")
          & md[c("grid_tariff")].isna() & md[c("energy_tariff")].isna())
    if ewh is True:
        ok = ok & boolcol("1_ewh")
    elif ewh is False:
        ok = ok & ~boolcol("1_ewh")
    cand = md[ok].copy()
    cand["n"] = pd.to_numeric(cand[c("num_data_points")], errors="coerce")
    cand = cand.sort_values("n", ascending=False)
    picked = []
    for _, r in cand.iterrows():
        mid = str(r[c("meter_id")]).strip()
        if f"smart_meter_data/{mid}.csv" not in zf.namelist():
            continue
        d = load_meter(zf, mid)
        if np.nanmax(d["inj"].values) > 0.1:          # installation injects PV power: skip
            continue
        if d["p"].loc[d.index < ts(SW_FOLDS[1])].isna().mean() > 0.02:
            continue
        if ewh is False:
            p = d["p"]
            tau = float(p[d.index < ts(SW_FOLDS[1])].quantile(Q))
            if tau < 1.0:                                # tiny peaks are not worth an alert
                continue
            Y, ok2, z2, armed2, onset2 = make_targets(p, tau, H)
            if int((onset2 & split_masks_sw(d.index)["test"]).sum()) < 100:
                continue
        picked.append(mid)
        if len(picked) >= k:
            break
    return picked


def score_report(c, s, rules=RULES, fixed=None):
    S, el, te, Hh = c["S"], c["elig"], c["S"]["test"], c["H"]
    va = S["val"]
    out = dict(ap_val=average_precision_score(c["z"][el & va], s[el & va]),
               ap_test=average_precision_score(c["z"][el & te], s[el & te]),
               auc_test=roc_auc_score(c["z"][el & te], s[el & te]))
    for r in rules:
        th = pick_threshold(s, el & va, c["onset"], va, r, H=Hh)
        e = event_eval(notify(s, th, el & te, Hh), c["onset"], te, Hh)
        out[r] = dict(thr=float(th), **{k: float(e[k]) for k in KEEP})
    if fixed is not None:
        e = event_eval(notify(s, fixed, el & te, Hh), c["onset"], te, Hh)
        out["fixed"] = dict(thr=float(fixed), **{k: float(e[k]) for k in KEEP})
    return out


def lead_label(c):
    return np.where(c["ok"], (c["Y"][:, 1:] > c["tau"]).any(1), False)


def setup(d, q=Q, Hh=H):
    p = d["p"]
    S = split_masks_sw(d.index, Hh)
    tau = float(p[d.index < ts(SW_FOLDS[1])].quantile(q))
    Y, ok, z, armed, onset = make_targets(p, tau, Hh)
    return dict(p=p, S=S, tau=tau, Y=Y, ok=ok, z=z, armed=armed, onset=onset, elig=armed & ok, H=Hh, X=swiss_features(d))


def run_house(d):
    c = setup(d)
    S, X, Y, ok, z = c["S"], c["X"], c["Y"], c["ok"], c["z"]
    tr, fit, stop, te = ok & S["train"], ok & S["fit"], ok & S["stop"], ok & S["test"]
    sc, fixed = {}, {}
    sc["Persistence"] = M.persistence(c["p"], Y)
    sc["Climatology"] = M.climatology(d.index, z, tr)
    fc = M.ridge_forecast(X, Y, tr)
    sc["Ridge forecast"] = fc.max(1)
    fixed["Ridge forecast"] = c["tau"]
    fc, _ = M.lgb_forecast(X, Y, fit, stop)
    sc["LightGBM forecast"] = fc.max(1)
    fixed["LightGBM forecast"] = c["tau"]
    sc["Logistic"] = M.logistic(X, z, tr)
    fixed["Logistic"] = 0.5
    sc["LightGBM classifier"], _ = M.lgb_classifier(X, z, fit, stop)
    fixed["LightGBM classifier"] = 0.5
    sc["Lead-aware classifier"], _ = M.lgb_classifier(X, lead_label(c), fit, stop)
    fixed["Lead-aware classifier"] = 0.5
    rep = {m: score_report(c, s, fixed=fixed.get(m)) for m, s in sc.items()}
    info = dict(tau=c["tau"], mean_kw=float(c["p"][S["test"]].mean()), n=int(len(d)),
                missing=float(d["p"].isna().mean()),
                test_start=str(d.index[te][0]), test_end=str(d.index[te][-1]),
                test_intervals=int(S["test"].sum()), test_armed=int((c["elig"] & S["test"]).sum()),
                rate_test=float(c["z"][c["elig"] & te].mean()),
                onsets_test=int((c["onset"] & S["test"]).sum()),
                onsets_day=float((c["onset"] & S["test"]).sum() / S["test"].sum() * 96),
                val_onsets=int((c["onset"] & S["val"]).sum()))
    # event counts for every model and rule, so that pooled precision and recall can be summed over houses
    counts = {}
    for m, s in sc.items():
        for r in RULES:
            if r not in rep[m]:
                continue
            e = event_eval(notify(s, rep[m][r]["thr"], c["elig"] & te, c["H"]), c["onset"], te, c["H"], detail=True)
            counts[f"{m}|{r}"] = dict(n_sent=int(e["n_sent"]), n_onsets=int(e["n_onsets"]), n_warned=int(e["n_warned"]),
                                      hits=int(round(e["n_sent"] * e["precision"])) if e["n_sent"] else 0, warned15=int((e["lead"] >= 15).sum()),
                                      warned30=int((e["lead"] >= 30).sum()), days=float(te.sum() * STEP_MIN / 1440))
        if "fixed" in rep[m]:
            e = event_eval(notify(s, rep[m]["fixed"]["thr"], c["elig"] & te, c["H"]), c["onset"], te, c["H"], detail=True)
            counts[f"{m}|fixed"] = dict(n_sent=int(e["n_sent"]), n_onsets=int(e["n_onsets"]), n_warned=int(e["n_warned"]),
                                        hits=int(round(e["n_sent"] * e["precision"])) if e["n_sent"] else 0, warned15=int((e["lead"] >= 15).sum()),
                                        warned30=int((e["lead"] >= 30).sum()), days=float(te.sum() * STEP_MIN / 1440))
    extra = dict(p=c["p"], onset=c["onset"], elig=c["elig"], test=te, score=sc["LightGBM forecast"],
                 thr=rep["LightGBM forecast"]["f1"]["thr"], tau=c["tau"], index=d.index)
    return rep, info, counts, extra


def pooled(houses):
    keys = set()
    for h in houses.values():
        keys.update(h["counts"])
    out = {}
    for k in sorted(keys):
        s = dict(n_sent=0, n_onsets=0, n_warned=0, hits=0, warned15=0, warned30=0, days=0.0)
        for h in houses.values():
            if k in h["counts"]:
                for f in s:
                    s[f] += h["counts"][k][f]
        P = s["hits"] / s["n_sent"] if s["n_sent"] else float("nan")
        R = s["n_warned"] / s["n_onsets"] if s["n_onsets"] else float("nan")
        out[k] = dict(precision=P, recall=R, f1=2 * P * R / (P + R) if P and R else 0.0,
                      recall15=s["warned15"] / s["n_onsets"], recall30=s["warned30"] / s["n_onsets"],
                      per_day=s["n_sent"] / s["days"], false_per_day=(s["n_sent"] - s["hits"]) / s["days"],
                      n_sent=s["n_sent"], n_onsets=s["n_onsets"], n_warned=s["n_warned"])
    return out


def main(group="ewh"):
    t0 = time.time()
    zf = zipfile.ZipFile(ZIP)
    md = read_metadata(zf)
    ids = pick_houses(md, zf, ewh=True if group == "ewh" else False)
    print("group", group, "houses:", ids, flush=True)
    houses, pkl = {}, {}
    md["_id"] = md.iloc[:, 0].astype(str).str.strip()
    for i, mid in enumerate(ids):
        d = load_meter(zf, mid)
        rep, info, counts, extra = run_house(d)
        row = md.loc[md["_id"] == mid].iloc[0]
        info["ewh"] = bool(str(row[next(c for c in md.columns if c.endswith("1_ewh"))]).lower() in ("true", "1"))
        info["meter_id"] = mid
        m = rep["LightGBM forecast"]["f1"]
        print(f"[{i+1}/{len(ids)}] {mid} tau={info['tau']:.2f} kW onsets={info['onsets_test']} "
              f"LGB forecast P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f} R15={m['recall15']:.3f} "
              f"({time.time()-t0:.0f} s)", flush=True)
        pkl[mid] = extra
        houses[mid] = dict(info=info, models=rep, counts=counts)
    out = dict(folds=SW_FOLDS, group=group, n_hours=N_HOUSES, features=FEATURES, groups=SW_GROUPS,
               houses=houses, pooled=pooled(houses))
    name = "swiss" if group == "ewh" else "swiss_noewh"
    json.dump(out, open(RES / f"{name}.json", "w"), indent=1, default=float)
    pickle.dump(pkl, open(RES / f"{name}.pkl", "wb"))
    print("done in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "ewh")

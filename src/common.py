"""Data preparation, peak definition, features, and the alert evaluation protocol."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "household_power_consumption.txt"
RES = ROOT / "results"
FIG = ROOT / "figures"

STEP_MIN = 15          # interval length in minutes
MIN_VALID = 10         # valid minutes needed to accept a 15-minute mean
Q = 0.90               # peak quantile, estimated on training data only
H = 4                  # alert horizon in intervals (60 minutes)
QUIET = 4              # quiet intervals that must precede a new peak onset

FOLDS = {
    # start of early-stopping block, end of training, end of validation, end of test
    "main":   ("2008-09-01", "2009-01-01", "2010-01-01", "2010-11-27"),
    "replay": ("2007-09-01", "2008-01-01", "2009-01-01", "2010-01-01"),
}


def load_minutes():
    df = pd.read_csv(RAW, sep=";", na_values="?", low_memory=False)
    df.index = pd.to_datetime(df.pop("Date") + " " + df.pop("Time"), format="%d/%m/%Y %H:%M:%S")
    df.columns = ["p", "q", "v", "i", "s1", "s2", "s3"]
    return df.astype("float32")


def make_intervals(raw, step=STEP_MIN):
    """Left-labelled interval means. Interval t covers [t, t+step)."""
    g = raw.resample(f"{step}min")
    out = g.mean()
    n = raw["p"].notna().resample(f"{step}min").sum()
    out[n < MIN_VALID * step / 15] = np.nan
    out["pmax"] = g["p"].max().where(out["p"].notna())
    out["pstd"] = g["p"].std().where(out["p"].notna())
    out["plast"] = raw["p"].resample(f"{step}min").last().where(out["p"].notna())
    return out


def make_features(d, step=STEP_MIN):
    """Everything here is known at the END of interval t."""
    day = 24 * 60 // step
    p = d["p"]
    f = {}
    for k in list(range(0, 9)) + [12, 16]:
        f[f"lag{k}"] = p.shift(k)
    f["pmax"], f["pstd"], f["plast"] = d["pmax"], d["pstd"], d["plast"]
    f["ramp1"] = p - p.shift(1)
    f["ramp4"] = p - p.shift(4)
    for w in (4, 16, day):
        r = p.rolling(w, min_periods=w // 2)
        f[f"mean{w}"], f[f"max{w}"] = r.mean(), r.max()
    for c in ("s1", "s2", "s3", "q", "v"):
        f[c] = d[c]
        f[c + "_m4"] = d[c].rolling(4, min_periods=2).mean()
    # load at the target clock time on earlier days (all in the past for h <= day)
    for h in range(1, 5):
        same = [p.shift(day * k - h) for k in range(1, 8)]
        f[f"d1_h{h}"], f[f"d7_h{h}"] = same[0], same[6]
        f[f"wk_mean_h{h}"] = pd.concat(same, axis=1).mean(axis=1)
    idx = d.index + pd.Timedelta(minutes=step)      # clock time when the forecast is issued
    hour = idx.hour + idx.minute / 60
    f["hour_sin"], f["hour_cos"] = np.sin(2*np.pi*hour/24), np.cos(2*np.pi*hour/24)
    f["hour"] = hour
    f["dow"] = idx.dayofweek
    f["weekend"] = (idx.dayofweek >= 5).astype(int)
    f["doy_sin"], f["doy_cos"] = np.sin(2*np.pi*idx.dayofyear/365.25), np.cos(2*np.pi*idx.dayofyear/365.25)
    X = pd.DataFrame({k: np.asarray(v, dtype="float32") for k, v in f.items()}, index=d.index)
    return X


GROUPS = {
    "calendar": ["hour", "hour_sin", "hour_cos", "dow", "weekend", "doy_sin", "doy_cos"],
    "sub-meters": ["s1", "s2", "s3", "s1_m4", "s2_m4", "s3_m4"],
    "voltage and reactive power": ["q", "q_m4", "v", "v_m4"],
    "previous days": [f"{a}_h{h}" for a in ("d1", "d7", "wk_mean") for h in range(1, 5)],
    "within-interval shape": ["pmax", "pstd", "plast"],
}


def make_targets(p, tau, H=H):
    """Future values, the window label, and the armed / onset flags."""
    Y = np.column_stack([p.shift(-h).values for h in range(1, H + 1)])
    ok = ~np.isnan(Y).any(1) & ~np.isnan(p.values)
    z = np.where(ok, (Y > tau).any(1), False)
    over = p.values > tau
    prev = np.column_stack([p.shift(k).values for k in range(QUIET)])
    armed = ~np.isnan(prev).any(1) & (prev <= tau).all(1)           # no peak in the last hour
    onset = np.zeros(len(p), bool)
    onset[1:] = over[1:] & armed[:-1]                                # first exceedance while armed
    return Y, ok, z, armed, onset


def split_masks(index, fold, H=H, step=STEP_MIN):
    es, tr, va, te = [pd.Timestamp(x) for x in FOLDS[fold]]
    last = index + pd.Timedelta(minutes=step * H)                    # start of last target interval
    return {
        "fit":   np.asarray(last < es),
        "stop":  np.asarray((index >= es) & (last < tr)),
        "train": np.asarray(last < tr),
        "val":   np.asarray((index >= tr) & (last < va)),
        "test":  np.asarray((index >= va) & (last < te)),
    }


def notify(score, thr, eligible, H=H):
    """Notifications: score >= thr while armed, then silence until the covered window has passed."""
    cand = np.flatnonzero(eligible & (score >= thr))
    sent, nxt = [], -1
    for t in cand:
        if t >= nxt:
            sent.append(t)
            nxt = t + H
    return np.asarray(sent, dtype=int)


def event_eval(sent, onset, in_split, H=H, step=STEP_MIN, detail=False):
    """Match notifications to onsets. A notification at t covers t+1..t+H."""
    N = len(onset)
    ons = np.flatnonzero(onset & in_split)
    first = np.full(N + H + 1, -1)
    for t in sent[::-1]:
        first[t + 1:t + H + 1] = t                                   # windows are disjoint
    lead = np.array([(s - first[s] - 1) * step if first[s] >= 0 else -1 for s in ons], dtype=float)
    cs = np.concatenate([[0], np.cumsum(onset)])
    hit = np.array([cs[min(t + H + 1, N)] - cs[t + 1] > 0 for t in sent], dtype=bool)
    hit2 = np.array([cs[min(t + H + 1, N)] - cs[min(t + 2, N)] > 0 for t in sent], dtype=bool)
    warned = lead >= 0
    P = hit.mean() if len(sent) else np.nan
    R = warned.mean() if len(ons) else np.nan
    P2 = hit2.mean() if len(sent) else 0.0
    R2 = (lead >= 15).mean() if len(ons) else 0.0
    days = in_split.sum() * step / 1440
    out = dict(precision=P, recall=R, f1=2*P*R/(P+R) if P and R else 0.0,
               f1_lead=2*P2*R2/(P2+R2) if P2 and R2 else 0.0, precision15=P2, missed=1-R, recall15=(lead >= 15).mean(), recall30=(lead >= 30).mean(),
               lead_mean=lead[warned].mean() if warned.any() else np.nan,
               lead_median=np.median(lead[warned]) if warned.any() else np.nan,
               per_day=len(sent)/days, false_per_day=(~hit).sum()/days,
               n_sent=len(sent), n_onsets=len(ons), n_warned=int(warned.sum()))
    if detail:
        out.update(ons=ons, lead=lead, hit=hit)
    return out


def pick_threshold(score, elig, onset, in_split, rule="f1", budget=2.0, H=H, step=STEP_MIN):
    """Choose the alert threshold on validation data only.

    f1: best event F1.  lead: best F1 when only onsets at least 15 minutes away count.
    budget: best recall with at most `budget` notifications per day."""
    s = score[elig]
    grid = np.unique(np.quantile(s[~np.isnan(s)], np.linspace(0.30, 0.999, 180)))
    best, bt = -1, grid[-1]
    for t in grid:
        m = event_eval(notify(score, t, elig, H), onset, in_split, H, step)
        if rule == "f1" and m["f1"] > best:
            best, bt = m["f1"], t
        if rule == "lead" and m["f1_lead"] > best:
            best, bt = m["f1_lead"], t
        if rule == "budget" and m["per_day"] <= budget and m["recall"] > best:
            best, bt = m["recall"], t
    return bt

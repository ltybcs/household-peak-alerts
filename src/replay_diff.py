"""Weekly block bootstrap for the replay split (test 2009) -> results/replay_diff.json

Paired differences reported in Sections 6.7 and 8.1:
  * LightGBM forecast vs LightGBM classifier (event F1 and early warnings)
  * LightGBM forecast with tuned threshold vs physical threshold theta = tau
"""
import json, pickle, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

RES = Path(__file__).resolve().parent.parent / "results"
c = pickle.load(open(RES / "replay.pkl", "rb"))
R = json.load(open(RES / "replay.json"))
p, on, el, te = c["p"], c["onset"], c["elig"], c["S"]["test"]
wk = ((p.index - p.index[te][0]).days // 7).values
nW = wk[te].max() + 1
B = np.random.default_rng(0).integers(0, nW, (4000, nW))
W = {}
for m, r in (("LightGBM forecast", "f1"), ("LightGBM forecast", "fixed"), ("LightGBM classifier", "f1")):
    s = c["scores"][m]
    sent = notify(s, R["models"][m][r]["thr"], el & te)
    e = event_eval(sent, on, te, detail=True)
    cnt = np.array([np.bincount(wk[sent], minlength=nW), np.bincount(wk[sent], weights=e["hit"], minlength=nW),
                    np.bincount(wk[e["ons"]], minlength=nW), np.bincount(wk[e["ons"]], weights=e["lead"] >= 0, minlength=nW),
                    np.bincount(wk[e["ons"]], weights=e["lead"] >= 15, minlength=nW)])
    T = cnt[:, B].sum(2)
    P, Rc, R15 = T[1] / T[0], T[3] / T[2], T[4] / T[2]
    F = 2 * P * Rc / (P + Rc)
    W[m, r] = dict(precision=P, recall=Rc, recall15=R15, f1=F)

out = {}
for a, ra, b, rb in (("LightGBM forecast", "f1", "LightGBM classifier", "f1"),
                     ("LightGBM classifier", "f1", "LightGBM forecast", "f1"),
                     ("LightGBM forecast", "f1", "LightGBM forecast", "fixed")):
    key = f"{a} {ra} - {b} {rb}"
    out[key] = {}
    for k in ("f1", "recall15", "recall", "precision"):
        d = W[a, ra][k] - W[b, rb][k]
        out[key][k] = [float(d.mean()), *np.percentile(d, [2.5, 97.5]).tolist()]
json.dump(out, open(RES / "replay_diff.json", "w"), indent=1)
for key, v in out.items():
    print(key)
    for k, (m, lo, hi) in v.items():
        print(f"  {k}: {m:+.3f} [{lo:+.3f}, {hi:+.3f}]")

"""Weekly block bootstrap and missed-peak analysis -> results/analysis.json"""
import json, pickle
from common import *
c = pickle.load(open(RES / "main.pkl", "rb")); R = json.load(open(RES / "main.json"))
p, on, el, te = c["p"], c["onset"], c["elig"], c["S"]["test"]
wk = ((p.index - p.index[te][0]).days // 7).values
out, W = {}, {}
nW = wk[te].max() + 1
B = np.random.default_rng(0).integers(0, nW, (4000, nW))
for r in ("f1", "lead", "budget", "fixed"):
    for m, s in c["scores"].items():
        if r not in R["models"][m]: continue
        sent = notify(s, R["models"][m][r]["thr"], el & te)
        e = event_eval(sent, on, te, detail=True)
        cnt = np.array([np.bincount(wk[sent], minlength=nW), np.bincount(wk[sent], weights=e["hit"], minlength=nW),
                        np.bincount(wk[e["ons"]], minlength=nW), np.bincount(wk[e["ons"]], weights=e["lead"] >= 0, minlength=nW),
                        np.bincount(wk[e["ons"]], weights=e["lead"] >= 15, minlength=nW)])
        T = cnt[:, B].sum(2)
        P, Rc, R15 = T[1]/T[0], T[3]/T[2], T[4]/T[2]; F = 2*P*Rc/(P+Rc)
        W[m, r] = dict(precision=P, recall=Rc, recall15=R15, f1=F)
        out[f"{m}|{r}"] = {k: np.percentile(v, [2.5, 97.5]).round(3).tolist() for k, v in W[m, r].items()}
        if m == "LightGBM forecast" and r == "f1":
            det, = [e]
diff = {}
for a, ra, b, rb in (("LightGBM forecast","f1","LightGBM forecast","fixed"), ("LightGBM forecast","f1","LightGBM classifier","f1"),
                     ("LightGBM forecast","f1","Logistic","f1"), ("LightGBM forecast","f1","Ridge forecast","f1"), ("LightGBM forecast","f1","Persistence","f1"),
                     ("Lead-aware classifier","f1","LightGBM classifier","f1")):
    diff[f"{a} {ra} - {b} {rb}"] = {k: [float(np.mean(W[a,ra][k]-W[b,rb][k])), *np.percentile(W[a,ra][k]-W[b,rb][k], [2.5,97.5]).tolist()] for k in W[a,ra]}
out["diff"] = diff
v = p.values; res = []
for s, l in zip(det["ons"], det["lead"]):
    k = s
    while k < len(v) and v[k] > c["tau"]: k += 1
    res.append((l, (k - s) * 15, v[s:k].max(), v[s-1], v[s] - v[s-1]))
D = pd.DataFrame(res, columns=["lead", "dur", "peak", "before", "jump"]); D["w"] = np.select([D.lead < 0, D.lead < 15], ["missed", "0 min"], ">=15 min")
print(D.groupby("w").agg(["median"]), D.w.value_counts(normalize=True)); out["missed"] = D.groupby("w").median().to_dict(); out["lead_share"] = D.w.value_counts(normalize=True).to_dict()
json.dump(out, open(RES / "analysis.json", "w"), indent=1)
for k in out:
    if "|" in k and ("Light" in k or "Lead" in k or "Pers" in k): print(k, out[k])
print(json.dumps(diff, indent=0))

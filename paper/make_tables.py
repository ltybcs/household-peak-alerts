"""Build every manuscript table from results/*.json -> paper/tables.json."""
import json, statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
R = json.load(open(RES / "main.json"))
RP = json.load(open(RES / "replay.json"))
A = json.load(open(RES / "analysis.json"))
AB = json.load(open(RES / "ablate.json"))
SENS = json.load(open(RES / "sens.json"))
SEEDS = json.load(open(RES / "seeds.json"))

T = {}
f3 = lambda x: f"{x:.3f}"
f2 = lambda x: f"{x:.2f}"
pct = lambda x: f"{100*x:.1f}%"


def add(key, caption, header, rows, note="", widths=None, font=8.0):
    T[key] = dict(caption=caption, header=header, rows=rows, note=note, widths=widths, font=font)


MODELS = ["Persistence", "Climatology", "Ridge forecast", "LightGBM forecast", "LightGBM q90 forecast",
          "Logistic", "MLP", "LightGBM classifier", "Lead-aware classifier"]
LABEL = {"Persistence": "Persistence", "Climatology": "Climatology (clock time, day type)",
         "Ridge forecast": "Ridge forecast", "LightGBM forecast": "LightGBM forecast",
         "LightGBM q90 forecast": "LightGBM 90% quantile forecast", "Logistic": "Logistic regression",
         "MLP": "MLP classifier (64, 32)", "LightGBM classifier": "LightGBM classifier",
         "Lead-aware classifier": "Lead-aware classifier"}

ML = R["models"]["LightGBM forecast"]
LA = R["models"]["Lead-aware classifier"]

# ---------------------------------------------------------------- symbols
add("t_symbols", "Notation used in the problem formulation and the evaluation protocol.",
    ["Symbol", "Meaning"],
    [["t", "index of a 15-minute interval; interval t covers [t, t+15) minutes"],
     ["p_{t}", "mean active power in interval t (kW)"],
     ["τ", "peak level: the 90th percentile of p_{t} in the training data"],
     ["q", "quantile that defines τ (0.90 in the main experiment)"],
     ["H", "alert horizon in intervals; an alert at t covers t+1, …, t+H (4 intervals = 60 minutes)"],
     ["Δ_{q}", "quiet time before a peak onset: Δ_{q} = 4 intervals (60 minutes)"],
     ["z_{t}", "window label: 1 if max(p_{t+1}, …, p_{t+H}) > τ, else 0"],
     ["a_{t}", "armed flag: 1 if no exceedance of τ occurred in t-Δ_{q}+1, …, t"],
     ["o_{t}", "peak onset: o_{t} = 1 if p_{t} > τ and a_{t-1} = 1"],
     ["s_{t}", "alert score computed from information available at the end of interval t"],
     ["θ", "alert threshold: an alert is sent when s_{t} ≥ θ and the interval is eligible"],
     ["ŷ_{t,h}", "forecast of p_{t+h} issued at the end of interval t"],
     ["L", "lead time of the first alert that covers an onset, in minutes"],
     ["P, R", "event precision and event recall"],
     ["R_{15}, R_{30}", "share of onsets flagged at least 15 (30) minutes before the onset"],
     ["T_{train}, T_{val}, T_{test}", "training, validation and test periods"]],
    widths=[13, 87])

# ---------------------------------------------------------------- closest studies
add("t_closest", "Closest studies compared by data, assumptions, evaluation, findings and limitations. 'n.r.' marks a detail that is not reported in the article. CRPS: continuous ranked probability score. The last column is our assessment relative to household peak alerts.",
    ["Study", "Data", "Task and main assumption", "Evaluation", "Main finding", "Limitation for peak alerts"],
    [["Xia et al. [@xia2024]", "Hundreds of households, two datasets", "Day-ahead load; consumption splits into a base part and peaks with a time and an amount", "Deterministic and probabilistic load forecasting performance", "Existing algorithms improve inside the framework", "Day-ahead horizon; false alarms and warning time n.r."],
     ["Gilbert et al. [@gilbert2023]", "742 London households and a hypothetical network", "Day-ahead half-hourly load and daily peak; exactly one peak per day", "CRPS over all periods and at peaks only; last third of each month held out", "CRPS at peaks improves by 6.0% for households and 8.2% for feeders", "Day-ahead distribution; no alert rule; household peak timing close to climatology"],
     ["Rasouli et al. [@rasouli2025]", "Residential load, dataset n.r.", "Very short-term load; each interval belongs to an on-, mid- or off-peak class", "Error by class; ANOVA over repeated runs", "Best method differs by class; deep learning is best on-peak", "Measures error within a class, not the change into a peak"],
     ["Yang et al. [@yang2022]", "42 Pecan Street users", "Single-household load; behaviour is similar at yearly and weekly scale", "Arctangent percentage error", "Average error 31.20%, range 18.70-45.95% across users", "Average error only"],
     ["Lemos-Vinasco et al. [@lemos2021]", "One inhabited house, Denmark", "Online probabilistic load; dependence between steps follows a Gaussian copula", "Probabilistic scores against recursive least squares", "Quantile and copula ensemble performs best", "One house; peaks are not a separate target"],
     ["Botman et al. [@botman2025]", "Two open datasets and one private Belgian dataset", "Short-term load; similar households exist in a pool", "Comparison with state-of-the-art probabilistic models", "Best on the open datasets with seven days of history", "Needs a pool of homes; peak alerts not addressed"],
     ["Geetha et al. [@geetha2021]", "Smart-meter data, several seasons", "Classification of peak demand level", "Accuracy, precision, recall", "Random forest reaches 95.67% accuracy", "Accuracy inflated when peaks are rare; warning time n.r."],
     ["Jai Ganesh et al. [@jaiganesh2025]", "UCI household dataset", "Load forecasting with a recurrent transformer", "RMSE, MAE, MAPE", "MAPE 1.08% against 2.11% for a bidirectional LSTM", "Same data as this study; average error only"],
     ["Moon et al. [@moon2020]", "UCI household dataset", "Load forecasting; peaks form a pattern that can be embedded", "Forecast error", "Error falls by 23.63%", "Peaks improve the forecast but are not scored as events"],
     ["Nathan and Pathmanaban [@nathan2026]", "UCI household dataset, hourly", "Load forecasting; a peak is load above 2.0 kW", "Forecast error, peak precision, false alarm rate, timing error", "Peak precision 64.31%, false alarm rate 3.54%, timing error 4.25 h", "Hourly data; alert rule and lead time n.r."],
     ["Komatsu and Kimura [@komatsu2020]", "273 small and medium-sized offices, Japan", "Alert when forecast demand exceeds a precaution threshold, 1-24 hours ahead", "Precision and recall of alerts", "Recall of 75.4% for the one-hour point forecast in one of the best cases", "Offices, not homes; alerts scored at preset horizons"],
     ["Fu et al. [@fu2022]", "Utility load, North Carolina, six test years", "Monthly peak day and daily peak hour; action when probability exceeds 3%", "Share of peaks captured; battery cycles per year", "69 of 72 monthly peak days captured", "System level; exactly one peak per period is assumed"],
     ["Portase and Potolea [@portase2026]", "One public household dataset", "Peak identification with environmental sensors as activity proxies", "Peak forecasting error; simulated peak reduction", "Error falls by 29%; peak reduction up to 36.36%", "Needs extra sensors; gains are simulated"],
     ["This study", "UCI house, 1-minute data 2006-2010; ten Swiss houses with and ten without a water heater, 15-minute data 2023-2024", "Peak onset within 60 minutes; peak level fixed from training data; one alert per hour at most", "Event precision, missed peaks, lead time, chronological split, block bootstrap", "LightGBM forecast: 73.2% of onsets flagged at precision 0.602; 27.7% flagged 15+ minutes ahead; F1 0.661", "One country and two measurement setups; no weather or occupancy data"]],
    note="The 'This study' row summarises results for the UCI house reported in Section 6; the Swiss results are reported in Section 7.",
    widths=[12, 14, 20, 17, 19, 18], font=6.8)

# ---------------------------------------------------------------- UCI variables
add("t_uci_vars", "Variables of the UCI household dataset [@hebrail] after loading, with the units used in this study.",
    ["Variable", "Column in the file", "Unit", "Description", "Role"],
    [["active power p", "Global_active_power", "kW", "household global minute-averaged active power", "target and input"],
     ["reactive power", "Global_reactive_power", "kW", "household global minute-averaged reactive power", "input"],
     ["voltage v", "Voltage", "V", "minute-averaged voltage", "input"],
     ["current", "Global_intensity", "A", "minute-averaged current intensity", "not used"],
     ["sub-meter 1", "Sub_metering_1", "Wh/min", "kitchen: dishwasher, oven, microwave", "input"],
     ["sub-meter 2", "Sub_metering_2", "Wh/min", "laundry room: washing machine, dryer, refrigerator", "input"],
     ["sub-meter 3", "Sub_metering_3", "Wh/min", "electric water heater and air conditioner", "input"],
     ["rest of the house", "derived", "Wh/min", "active energy not covered by the three sub-meters", "description only"]],
    note="The original file has 2,075,259 one-minute records from 16 December 2006 to 26 November 2010. Of these, 1.25% have at least one missing field, marked by '?' in the file.",
    widths=[13, 18, 8, 43, 18])

# ---------------------------------------------------------------- Swiss variables
add("t_swiss_vars", "Variables of the Swiss smart-meter dataset [@kaiser2026] used in the second experiment.",
    ["Variable", "Column in the file", "Unit", "Description", "Role"],
    [["active energy", "kWh_to_installation", "kWh per 15 min", "active energy withdrawn from the grid in the interval", "target and input"],
     ["reactive energy", "kvarh_to_installation", "kvarh per 15 min", "reactive energy withdrawn during active withdrawal", "input"],
     ["injected energy", "kWh_to_grid", "kWh per 15 min", "active energy fed back to the grid (PV)", "screening only"],
     ["installation type", "0_installation_type", "-", "apartment, single-family house, heat pump, common areas", "screening only"],
     ["major loads", "1_ewh, 1_hp, 1_ev, 1_storage_heating, …", "-", "reported water heater, heat pump, charger, heating", "screening only"],
     ["pilot participation", "2_energy_tariff, 2_grid_tariff, 2_*_control", "-", "tariff and load-control assignment of the pilot", "screening only"],
     ["availability", "0_num_data_points", "intervals", "number of 15-minute steps with all energy values", "screening only"]],
    note="All files use semicolons as separators. Timestamps are UTC at the start of each 15-minute interval; calendar features use Europe/Zurich local time.",
    widths=[13, 22, 11, 36, 18])

# ---------------------------------------------------------------- features
add("t_features", "Feature groups. All features are known at the end of interval t. The UCI data use 51 features; the Swiss data use 40, without sub-meters, voltage and within-interval shape.",
    ["Group", "Count", "Features", "What they carry"],
    [["recent load", "13", "lag0, …, lag8, lag12, lag16, ramp1, ramp4", "load in up to 16 intervals back; change over 15 minutes and over one hour"],
     ["rolling load", "6", "mean4, mean16, mean96, max4, max16, max96", "rolling mean and maximum over 1 hour, 4 hours and 24 hours"],
     ["sub-meters", "6", "s1, s2, s3, s1_m4, s2_m4, s3_m4", "sub-meter readings and their one-hour means (UCI only)"],
     ["voltage and reactive power", "4", "q, q_m4, v, v_m4", "reactive power and voltage, with one-hour means (UCI only)"],
     ["within-interval shape", "3", "pmax, pstd, plast", "maximum, standard deviation and last minute of the current interval (UCI only)"],
     ["previous days", "12", "d1_h1..d1_h4, d7_h1..d7_h4, wk_mean_h1..wk_mean_h4", "load at the target clock time on the previous day, seven days back, and the mean over 7 days"],
     ["calendar", "7", "hour, hour_sin, hour_cos, dow, weekend, doy_sin, doy_cos", "clock time at which the forecast is issued, weekday and season"]],
    widths=[17, 6, 40, 37])

# ---------------------------------------------------------------- splits
splits_rows = []
for name, fold in (("Main", R), ("Replay", RP)):
    for k, lab in (("fit", "fitting"), ("stop", "early stopping"), ("train", "training (total)"), ("val", "validation"), ("test", "test")):
        s = fold["splits"][k]
        splits_rows.append([name if k == "fit" else "", lab, s["start"][:10], s["end"][:10], f"{s['n']:,}", f"{s['ok']:,}",
                            f"{s['armed']:,}", pct(s["rate_all"]), pct(s["rate_armed"]), f"{s['onsets']:,}", f2(s["onsets_day"])])
add("t_splits", "Chronological splits of the UCI data for the main experiment and for the replay with every split one year earlier.",
    ["Split", "Role", "First interval", "Last interval", "Intervals", "Valid", "Eligible", "Peak state", "Peak state, eligible", "Onsets", "Onsets/day"],
    splits_rows,
    note="Peak state is the share of intervals whose window label is 1. Eligible intervals are armed and have a complete target window. Onsets per day are counted per calendar day of the split. The fitting block is the earlier part of training used to fit the trees; the early stopping block is the last part of training, used for early stopping of LightGBM.",
    widths=[8, 14, 11, 11, 9, 8, 8, 8, 11, 8, 8], font=7.5)

# ---------------------------------------------------------------- hyperparameters
add("t_hyper", "Model settings and training protocol.",
    ["Component", "Setting"],
    [["LightGBM (all variants)", "learning rate 0.03; 31 leaves; minimum 100 samples per leaf; feature fraction 0.7; bagging fraction 0.8 with frequency 1; L2 penalty 5.0; up to 2,000 rounds; early stopping after 80 rounds without improvement on the stopping block; 2 threads"],
     ["LightGBM forecast", "one regression model per horizon h = 1, …, 4 with squared error; the score is the maximum of the four forecasts"],
     ["LightGBM 90% quantile", "as above with the quantile objective at α = 0.9"],
     ["Ridge forecast", "one linear model per horizon; α = 10; median imputation and standardisation inside the pipeline; hour and weekday one-hot encoded"],
     ["Logistic regression", "binary target z_{t}; L2 penalty with α = 10; maximum 2,000 iterations; same preprocessing as Ridge"],
     ["MLP classifier", "two hidden layers of 64 and 32 units; α = 10^{-2}; batch 512; initial learning rate 5 × 10^{-4}; early stopping with patience 8 epochs; maximum 60 epochs"],
     ["LightGBM classifier", "binary objective on z_{t}; the score is the predicted probability"],
     ["Lead-aware classifier", "LightGBM classifier trained on the label 1 if max(p_{t+2}, p_{t+3}, p_{t+4}) > τ, i.e. peaks at least 15 minutes away"],
     ["Threshold grid", "180 quantiles of the validation scores between the 30th and 99.9th percentile"],
     ["Bootstrap", "4,000 weekly block resamples of the test period; 95% percentile intervals"]],
    widths=[20, 80], font=7.5)

# ---------------------------------------------------------------- main results
rows = []
for m in MODELS:
    e = R["models"][m]["f1"]
    lo, hi = A[f"{m}|f1"]["f1"]
    rows.append([LABEL[m], f3(e["precision"]), f3(e["recall"]), f3(e["f1"]), f"[{lo:.3f}, {hi:.3f}]",
                 pct(e["recall15"]), pct(e["recall30"]), f2(e["per_day"]), f2(e["false_per_day"])])
add("t_main", "Alerts on the UCI test period (January to November 2010, 646 onsets) with the threshold chosen for the best event F1 on the validation year 2009.",
    ["Model", "Precision", "Recall", "Event F1", "F1 95% interval", "15+ min ahead", "30+ min ahead", "Alerts/day", "False alerts/day"],
    rows,
    note="All models share the event definition, alert rule, features and splits. Intervals come from the weekly block bootstrap. A false alert is an alert that is not followed by an onset within its 60-minute window.",
    widths=[24, 9, 8, 8, 14, 10, 10, 8, 10], font=7.5)

# ---------------------------------------------------------------- threshold rules
rows = []
for lab, e in (("Physical peak level (θ = τ)", ML["fixed"]), ("At most 2 alerts per day on validation", ML["budget"]),
               ("Best event F1 on validation (main result)", ML["f1"]), ("Best F1 counting only onsets 15+ min away", ML["lead"])):
    rows.append([lab, f2(e["thr"]), pct(e["recall15"]), f3(e["recall"]), f3(e["precision"]), f3(e["f1"]), f2(e["per_day"]), f2(e["false_per_day"])])
rows.append(["Lead-aware classifier, tuned for F1", f3(LA["f1"]["thr"]), pct(LA["f1"]["recall15"]), f3(LA["f1"]["recall"]), f3(LA["f1"]["precision"]), f3(LA["f1"]["f1"]), f2(LA["f1"]["per_day"]), f2(LA["f1"]["false_per_day"])])
rows.append(["Lead-aware classifier, rule 'lead'", f3(LA["lead"]["thr"]), pct(LA["lead"]["recall15"]), f3(LA["lead"]["recall"]), f3(LA["lead"]["precision"]), f3(LA["lead"]["f1"]), f2(LA["lead"]["per_day"]), f2(LA["lead"]["false_per_day"])])
add("t_rules", "The same LightGBM forecast under four threshold rules, and the lead-aware classifier.",
    ["Model and rule", "Threshold", "15+ min ahead", "Recall", "Precision", "Event F1", "Alerts/day", "False/day"],
    rows,
    note="Threshold values of the forecast rows are in kW of forecast mean power. The first four rows use one trained model; only the threshold changes.",
    widths=[34, 9, 10, 8, 9, 8, 9, 9], font=7.5)

# ---------------------------------------------------------------- lead time groups
mk = A["missed"]; ls = A["lead_share"]
add("t_lead", "Properties of peak onsets grouped by the outcome of the alert system (LightGBM forecast, tuned threshold, 646 onsets).",
    ["Group", "Share of onsets", "Load before the onset (kW)", "Jump into the peak (kW)", "Peak value (kW)", "Duration of the peak (min)"],
    [[">= 15 minutes ahead", pct(ls[">=15 min"]), f2(mk["before"][">=15 min"]), f2(mk["jump"][">=15 min"]), f2(mk["peak"][">=15 min"]), f"{mk['dur']['>=15 min']:.0f}"],
     ["Flagged at 0 minutes", pct(ls["0 min"]), f2(mk["before"]["0 min"]), f2(mk["jump"]["0 min"]), f2(mk["peak"]["0 min"]), f"{mk['dur']['0 min']:.0f}"],
     ["Missed", pct(ls["missed"]), f2(mk["before"]["missed"]), f2(mk["jump"]["missed"]), f2(mk["peak"]["missed"]), f"{mk['dur']['missed']:.0f}"]],
    note="Values are medians within each group. The duration is measured from the onset interval to the first interval below the peak level again.",
    widths=[20, 13, 15, 15, 14, 15])

# ---------------------------------------------------------------- forecast accuracy
rows = []
for k, lab in (("Persistence", "Persistence"), ("Same time yesterday", "Same load as yesterday"), ("Weekly mean profile", "Weekly mean profile"),
               ("Ridge", "Ridge forecast"), ("LightGBM mean", "LightGBM forecast (mean)"), ("LightGBM q90", "LightGBM forecast (90% quantile)")):
    F = R["forecast"][k]
    rows.append([lab] + [f3(x) for x in F["mae"]] + [f2(F["rmse"][0])] + [f2(x) for x in F["bias_peak"]])
add("t_forecast", "Forecast accuracy on the UCI test period by horizon.",
    ["Forecast", "MAE 15 min", "MAE 30 min", "MAE 45 min", "MAE 60 min", "RMSE 15 min", "Bias at peaks 15 min", "Bias 30 min", "Bias 45 min", "Bias 60 min"],
    rows,
    note="Bias at peaks is the mean of (forecast minus load) over intervals whose true load is above the peak level. Negative values mean that the forecast is below the true load. All values are in kW.",
    widths=[22, 7, 7, 7, 7, 8, 10, 8, 8, 8], font=7.2)

# ---------------------------------------------------------------- ablation
order = ["All features", "Without voltage and reactive power", "Without calendar", "Without previous days",
         "Without within-interval shape", "Without sub-meters", "Lagged load + calendar", "Lagged load only"]
lab = {"All features": "All 51 features", "Without voltage and reactive power": "Without voltage and reactive power",
       "Without calendar": "Without calendar", "Without previous days": "Without previous days",
       "Without within-interval shape": "Without within-interval shape", "Without sub-meters": "Without sub-meters",
       "Lagged load + calendar": "Lagged load and calendar", "Lagged load only": "Lagged load only"}
rows = []
for n in order:
    L = AB[n]
    rows.append([lab[n]] + [f3(st.mean(x["f1"][k] for x in L)) for k in ("precision", "recall", "f1", "f1_lead", "recall15", "recall30")] + [f3(st.pstdev(x["f1"]["f1"] for x in L))])
add("t_ablation", "Feature ablation with the LightGBM classifier on the UCI data; mean over three seeds.",
    ["Feature set", "Precision", "Recall", "Event F1", "F1, 15+ min label", "15+ min ahead", "30+ min ahead", "SD of F1"],
    rows,
    note="F1, 15+ min label is the event F1 when only onsets at least 15 minutes away count as hits; the column '15+ min ahead' reports the share of all onsets flagged that early.",
    widths=[30, 9, 8, 9, 12, 10, 10, 9])

# ---------------------------------------------------------------- sensitivity
rows = []
for k, v in SENS.items():
    c = v["LightGBM classifier"]["f1"]; l = v["Logistic"]["f1"]; pe = v["Persistence"]["f1"]
    rows.append(["q = " + k.split(",")[0][2:] + ", H = " + k.split("H=")[1], f2(v["tau"]), pct(v["rate"]),
                 f3(pe["f1"]), pct(pe["recall15"]), f3(l["f1"]), pct(l["recall15"]), f3(c["f1"]), pct(c["recall15"]), f2(c["per_day"])])
add("t_sens", "Sensitivity to the peak quantile q and the alert horizon H, with thresholds tuned on validation data.",
    ["Setting", "τ (kW)", "Peak state in test", "Persistence F1", "Pers. 15+ min", "Logistic F1", "Log. 15+ min", "LGBM clf. F1", "Clf. 15+ min", "Clf. alerts/day"],
    rows,
    note="The main setting is q = 0.90 and H = 60 min (four intervals). Peak state is the share of eligible test intervals whose window label is 1.",
    widths=[17, 8, 11, 10, 10, 10, 9, 10, 9, 10], font=7.3)

# ---------------------------------------------------------------- replay and seeds
rows = []
for m in ("Persistence", "Climatology", "Ridge forecast", "Logistic", "MLP", "LightGBM forecast", "LightGBM classifier", "Lead-aware classifier"):
    a = R["models"][m]["f1"]; b = RP["models"][m]["f1"]
    rows.append([LABEL[m], f3(a["f1"]), pct(a["recall15"]), f3(b["precision"]), f3(b["recall"]), f3(b["f1"]), pct(b["recall15"]), f2(b["per_day"])])
add("t_replay", "Robustness: the main split (test Jan-Nov 2010, 646 onsets) and the replay with every split one year earlier (test 2009, 730 onsets).",
    ["Model", "Main F1", "Main 15+ min", "Replay precision", "Replay recall", "Replay F1", "Replay 15+ min", "Replay alerts/day"],
    rows, note="The replay peak level is 2.74 kW (90th percentile of the 2006-2007 training load, against 2.61 kW in the main split). Thresholds are tuned on the validation year of each split.",
    widths=[25, 9, 11, 12, 11, 10, 12, 12], font=7.5)

rows = []
for m in ("LightGBM forecast", "LightGBM classifier", "Lead-aware classifier", "MLP"):
    L = SEEDS.get(m, [])
    if not L:
        continue
    r = [x["f1"]["recall"] for x in L]
    rows.append([LABEL[m], f3(st.mean(x["f1"]["f1"] for x in L)), f3(st.stdev(x["f1"]["f1"] for x in L)),
                 f3(min(x["f1"]["f1"] for x in L)), f3(max(x["f1"]["f1"] for x in L)),
                 pct(st.mean(r)), f"{100 * min(r):.1f}-{100 * max(r):.1f}%",
                 pct(st.mean(x["f1"]["recall15"] for x in L)), f3(st.mean(x["f1"]["precision"] for x in L))])
add("t_seeds", "Variation over five random seeds (UCI test period, tuned thresholds).",
    ["Model", "Mean F1", "SD of F1", "Min F1", "Max F1", "Mean recall", "Recall range", "Mean 15+ min ahead", "Mean precision"], rows,
    widths=[25, 8, 8, 8, 8, 10, 12, 12, 10], font=7.3)

# ---------------------------------------------------------------- Swiss blocks
def swiss_block(prefix, fname, group_title, tau_note):
    SW = json.load(open(RES / fname))
    houses = SW["houses"]
    ids = list(houses)
    rows = []
    for mid in ids:
        h = houses[mid]; inf = h["info"]
        rows.append([mid, "yes" if inf.get("ewh") else "no", f2(inf["tau"]), f3(inf["mean_kw"]), f"{inf['missing']*100:.1f}%",
                     pct(inf["rate_test"]), f"{inf['onsets_test']:,}", f2(inf["onsets_day"])])
    add(f"{prefix}_houses", f"The ten Swiss single-family houses {group_title} used in the second experiment.",
        ["Meter", "Water heater", "τ (kW)", "Mean load in test (kW)", "Missing intervals", "Peak state in test", "Test onsets", "Onsets/day"],
        rows, note=tau_note, widths=[12, 12, 10, 17, 13, 14, 11, 11], font=7.5)
    sw = lambda mid, m, r="f1": houses[mid]["models"][m][r]
    rows = []
    for mid in ids:
        a = sw(mid, "LightGBM forecast"); b = sw(mid, "LightGBM classifier"); c = sw(mid, "Persistence"); d = sw(mid, "LightGBM forecast", "fixed")
        rows.append([mid, f3(a["precision"]), f3(a["recall"]), f3(a["f1"]), pct(a["recall15"]),
                     f3(c["f1"]), pct(c["recall15"]), f3(b["f1"]), pct(b["recall15"]), f3(d["f1"])])

    def ms(m, r, k):
        v = [sw(mid, m, r)[k] for mid in ids]
        if k in ("precision", "recall", "f1"):
            return f"{st.mean(v):.3f} ± {st.stdev(v):.3f}"
        return f"{100*st.mean(v):.1f}% ± {100*st.stdev(v):.1f}"

    rows.append(["Mean ± SD", ms("LightGBM forecast", "f1", "precision"), ms("LightGBM forecast", "f1", "recall"), ms("LightGBM forecast", "f1", "f1"), ms("LightGBM forecast", "f1", "recall15"),
                 ms("Persistence", "f1", "f1"), ms("Persistence", "f1", "recall15"), ms("LightGBM classifier", "f1", "f1"), ms("LightGBM classifier", "f1", "recall15"),
                 ms("LightGBM forecast", "fixed", "f1")])
    P = SW["pooled"]
    pl = lambda m, r, k: P[f"{m}|{r}"][k]
    rows.append(["Pooled", f3(pl("LightGBM forecast", "f1", "precision")), f3(pl("LightGBM forecast", "f1", "recall")), f3(pl("LightGBM forecast", "f1", "f1")), pct(pl("LightGBM forecast", "f1", "recall15")),
                 f3(pl("Persistence", "f1", "f1")), pct(pl("Persistence", "f1", "recall15")), f3(pl("LightGBM classifier", "f1", "f1")), pct(pl("LightGBM classifier", "f1", "recall15")),
                 f3(pl("LightGBM forecast", "fixed", "f1"))])
    add(f"{prefix}_main", f"Peak-alert results on the Swiss houses {group_title}, test period July-December 2024 (tuned thresholds unless marked).",
        ["House", "LGBM fc. P", "LGBM fc. R", "LGBM fc. F1", "LGBM fc. 15+", "Persist. F1", "Persist. 15+", "LGBM clf. F1", "Clf. 15+", "LGBM fc., θ = τ"],
        rows,
        note="Per-house rows are single runs on each house. The mean row gives the mean and standard deviation across the ten houses. The pooled row sums alerts and onsets over the houses and therefore gives more weight to houses with more peaks. Columns marked 15+ give the share of onsets flagged at least 15 minutes ahead.",
        widths=[13, 9, 9, 10, 10, 9, 9, 10, 9, 12], font=7.2)
    rows = []
    for m in ("Persistence", "Climatology", "Ridge forecast", "Logistic", "LightGBM classifier", "Lead-aware classifier", "LightGBM forecast"):
        e = P[f"{m}|f1"]
        rows.append([LABEL[m], f3(e["precision"]), f3(e["recall"]), f3(e["f1"]), pct(e["recall15"]), pct(e["recall30"]), f2(e["per_day"]), f2(e["false_per_day"])])
    add(f"{prefix}_models", f"Pooled results of all models on the ten Swiss houses {group_title} (tuned thresholds).",
        ["Model", "Precision", "Recall", "Event F1", "15+ min ahead", "30+ min ahead", "Alerts/day", "False alerts/day"], rows,
        widths=[25, 10, 9, 9, 12, 12, 10, 12])
    rows = []
    for m, r, lab_ in (("LightGBM forecast", "fixed", "LightGBM forecast, θ = τ"), ("LightGBM forecast", "budget", "LightGBM forecast, at most 2 alerts/day"),
                       ("LightGBM forecast", "f1", "LightGBM forecast, best event F1"), ("LightGBM forecast", "lead", "LightGBM forecast, best F1, 15+ min away"),
                       ("Lead-aware classifier", "f1", "Lead-aware classifier, tuned for F1"), ("LightGBM classifier", "fixed", "LightGBM classifier, probability 0.5")):
        e = P[f"{m}|{r}"]
        rows.append([lab_, f3(e["recall15"]), f3(e["recall"]), f3(e["precision"]), f3(e["f1"]), f2(e["per_day"]), f2(e["false_per_day"])])
    add(f"{prefix}_rules", f"Threshold rules and models pooled over the ten Swiss houses {group_title}.",
        ["Rule", "15+ min ahead", "Recall", "Precision", "Event F1", "Alerts/day", "False/day"], rows,
        widths=[38, 11, 10, 11, 11, 11, 11])
    return SW


SW_A = swiss_block("tsw", "swiss.json", "with an electric water heater",
                   "Meter identifiers are the anonymised identifiers of the published dataset. All selected houses have an electric resistance water heater, no heat pump, no electric heating, no PV injection, no EV charger, no pilot control and less than 2% missing intervals in 2023.")
SW_B = swiss_block("tnw", "swiss_noewh.json", "without an electric water heater",
                   "Meter identifiers are the anonymised identifiers of the published dataset. The houses have no electric water heater, heat pump, electric heating, PV injection, EV charger or pilot control, less than 2% missing intervals in 2023, a 2023 peak level of at least 1.0 kW and at least 100 test onsets.")
houses = SW_A["houses"]; ids = list(houses)

# ---------------------------------------------------------------- datasets compared
main_test = R["splits"]["test"]
n_onsets_sw = sum(h["info"]["onsets_test"] for h in SW_A["houses"].values()) + sum(h["info"]["onsets_test"] for h in SW_B["houses"].values())
add("t_datasets", "The two datasets used in the study.",
    ["Property", "UCI household data [@hebrail]", "Swiss smart-meter data [@kaiser2026]"],
    [["Location", "Sceaux, near Paris, France", "canton of Zurich, Switzerland"],
     ["Period", "December 2006 - November 2010", "January 2023 - December 2024"],
     ["Resolution", "1 minute, averaged to 15-minute means", "15-minute energy values"],
     ["Households in the file", "1", "2,447 installations (495 single-family houses)"],
     ["Households in this study", "1", "20 single-family houses in two groups of ten"],
     ["Variables", "active and reactive power, voltage, current, 3 sub-meters", "active and reactive energy; no sub-meters"],
     ["Peak level τ", "2.61 kW (90th percentile of 2007-2008)", "per house, from the 90th percentile of 2023"],
     ["Training period", "16 Dec 2006 - 31 Dec 2008", "1 Jan 2023 - 31 Dec 2023"],
     ["Validation period", "1 Jan 2009 - 31 Dec 2009", "1 Jan 2024 - 30 Jun 2024"],
     ["Test period", "1 Jan 2010 - 26 Nov 2010", "1 Jul 2024 - 31 Dec 2024"],
     ["Test onsets", f"{main_test['onsets']:,}", f"{n_onsets_sw:,} in 20 houses"],
     ["Features", "51", "40"]],
    widths=[20, 40, 40])

# ---------------------------------------------------------------- appendix: all rules
rows = []
for m in MODELS:
    first = True
    for r, rl in (("fixed", "θ = τ" if m not in ("Logistic", "MLP", "LightGBM classifier", "Lead-aware classifier") else "p = 0.5"), ("budget", "budget 2/day"), ("f1", "best F1"), ("lead", "best F1, 15+ min")):
        if r not in R["models"][m]:
            continue
        e = R["models"][m][r]
        rows.append([LABEL[m] if first else "", rl, f3(e["thr"]), f3(e["precision"]), f3(e["recall"]), f3(e["f1"]), f3(e["f1_lead"]), pct(e["recall15"]), pct(e["recall30"]), f2(e["per_day"]), f2(e["false_per_day"])])
        first = False
add("t_all_rules", "Complete results for all models and all threshold rules on the UCI test period.",
    ["Model", "Rule", "Threshold", "Precision", "Recall", "F1", "F1, 15+ min", "15+ min ahead", "30+ min ahead", "Alerts/day", "False/day"], rows,
    note="For forecasts the threshold is in kW; for classifiers it is a probability; climatology scores are frequencies of the window label. F1, 15+ min counts only onsets at least 15 minutes after the alert as hits.",
    widths=[21, 14, 8, 8, 7, 7, 8, 8, 8, 8, 8], font=6.8)

# ---------------------------------------------------------------- appendix: full feature list
feat_desc = {
    "lag0": "mean power in interval t", "lag1": "mean power in t-1", "lag2": "mean power in t-2", "lag3": "mean power in t-3",
    "lag4": "mean power in t-4 (1 hour back)", "lag5": "mean power in t-5", "lag6": "mean power in t-6", "lag7": "mean power in t-7",
    "lag8": "mean power in t-8 (2 hours back)", "lag12": "mean power in t-12 (3 hours back)", "lag16": "mean power in t-16 (4 hours back)",
    "ramp1": "difference p(t) - p(t-1)", "ramp4": "difference p(t) - p(t-4)",
    "mean4": "rolling mean over 4 intervals", "mean16": "rolling mean over 16 intervals (4 hours)", "mean96": "rolling mean over 96 intervals (24 hours)",
    "max4": "rolling maximum over 4 intervals", "max16": "rolling maximum over 16 intervals", "max96": "rolling maximum over 96 intervals",
    "s1": "sub-meter 1 (kitchen) energy", "s2": "sub-meter 2 (laundry room) energy", "s3": "sub-meter 3 (water heater, air conditioner) energy",
    "s1_m4": "sub-meter 1, rolling mean over 4 intervals", "s2_m4": "sub-meter 2, rolling mean over 4 intervals", "s3_m4": "sub-meter 3, rolling mean over 4 intervals",
    "q": "reactive power", "q_m4": "reactive power, rolling mean over 4 intervals", "v": "voltage", "v_m4": "voltage, rolling mean over 4 intervals",
    "pmax": "maximum minute value inside interval t", "pstd": "standard deviation of the minutes inside interval t", "plast": "last minute value of interval t",
    "hour": "hour of the forecast-issue time (decimal)", "hour_sin": "sine of the hour", "hour_cos": "cosine of the hour",
    "dow": "day of week (0-6)", "weekend": "1 on Saturday and Sunday", "doy_sin": "sine of the day of year", "doy_cos": "cosine of the day of year",
}
for h in range(1, 5):
    for a, what in (("d1", "same clock time yesterday"), ("d7", "same clock time seven days ago"), ("wk_mean", "mean over the past seven days at that clock time")):
        feat_desc[f"{a}_h{h}"] = f"load {what}, {15*h} minutes after the issue time"
rows = [[k, v, f"{R['importance'].get(k, 0):,.0f}"] for k, v in feat_desc.items()]
rows.sort(key=lambda r: -float(r[2].replace(",", "")))
add("t_feature_list", "The 51 UCI features, their meaning and gain importance in the LightGBM classifier.",
    ["Feature", "Description", "Total gain"], rows,
    note="Total gain is summed over all splits of the boosted trees of the classifier trained on the main split.",
    widths=[13, 65, 12], font=7.0)

# ---------------------------------------------------------------- appendix: Swiss per-house and no-EWH models
rows = []
for mid in ids:
    first = True
    for m in ("Persistence", "Ridge forecast", "LightGBM forecast", "LightGBM classifier", "Lead-aware classifier"):
        e = houses[mid]["models"][m]["f1"]
        rows.append([mid if first else "", LABEL[m], f3(e["precision"]), f3(e["recall"]), f3(e["f1"]), pct(e["recall15"]), f2(e["per_day"])])
        first = False
add("t_swiss_perhouse", "Per-house results of five models on the Swiss houses with a water heater (tuned thresholds).",
    ["House", "Model", "Precision", "Recall", "Event F1", "15+ min ahead", "Alerts/day"], rows,
    widths=[10, 27, 12, 12, 12, 12, 12], font=7.0)

rows = []
ids_b = list(SW_B["houses"])
for mid in ids_b:
    first = True
    for m in ("Persistence", "Ridge forecast", "LightGBM forecast", "LightGBM classifier", "Lead-aware classifier"):
        e = SW_B["houses"][mid]["models"][m]["f1"]
        rows.append([mid if first else "", LABEL[m], f3(e["precision"]), f3(e["recall"]), f3(e["f1"]), pct(e["recall15"]), f2(e["per_day"])])
        first = False

add("tnw_all", "Per-house results of five models on the Swiss houses without a water heater (tuned thresholds).",
    ["House", "Model", "Precision", "Recall", "Event F1", "15+ min ahead", "Alerts/day"], rows,
    widths=[10, 27, 12, 12, 12, 12, 12], font=7.0)

json.dump({"tables": T, "house_ids": ids, "house_ids_noewh": list(SW_B["houses"])}, open(HERE / "tables.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
print("tables:", len(T))

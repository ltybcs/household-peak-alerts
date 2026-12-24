# 3 Dataset and Problem Formulation

This section describes the two datasets, defines what counts as a peak and as an alert, and states the metrics. [[T:t_symbols]] collects the notation used in the rest of the paper.

[[TAB:t_symbols]]

## 3.1 Datasets

[[T:t_datasets]] compares the two datasets. The first is the classical UCI household record, which supplies minute-level detail from one house. The second is a recent Swiss smart-meter record, which supplies 15-minute data from many houses in 2023 and 2024.

[[TAB:t_datasets]]

### 3.1.1 UCI Individual Household Electric Power Consumption

The UCI dataset [@hebrail] contains 2,075,259 one-minute measurements from one house in Sceaux, 7 km south of Paris, between December 2006 and November 2010. The file records global active power, global reactive power, voltage, current intensity and three sub-metering channels, given in watt-hours of active energy per minute. Sub-meter 1 covers the kitchen with a dishwasher, an oven and a microwave; sub-meter 2 covers the laundry room with a washing machine, a tumble dryer, a refrigerator and a light; sub-meter 3 covers an electric water heater and an air conditioner. The rest of the house is the difference between the global active energy and the sum of the three sub-meters. [[T:t_uci_vars]] lists the variables and the units used here.

[[TAB:t_uci_vars]]

About 1.25% of the rows have at least one missing field, and the file marks such fields with a question mark. Missing values are not rare in specific periods: April 2007 and the second half of 2010 contain longer gaps. For an alert system a missing interval is not a zero; a peak can hide inside a gap. We therefore aggregate the minute values to 15-minute intervals and accept an interval only when at least 10 of its 15 minutes are valid. An interval with fewer valid minutes is left empty. This rule removes short drop-outs and keeps the time grid regular at 96 intervals per day. After aggregation the main split has 138,344 intervals, of which 136,551 contain enough data; the share of empty intervals is 0.4% in training, 0.8% in validation and 3.7% in the test period.

The 15-minute mean power p_{t} is the target of the forecasters and the basis of the peak definition. Three additional summaries of the minutes inside interval t are used as features: the maximum minute value, the standard deviation of the minutes and the last minute of the interval. They are known only at the end of the interval, like every other feature. Two further design choices use the sub-meters and the electrical variables. Voltage and reactive power describe the state of the electrical installation; sub-meters describe which part of the house is consuming. Both are available at the moment the forecast is issued and are therefore legitimate inputs for a forecast.

### 3.1.2 Swiss smart-meter load profiles

The Swiss dataset [@kaiser2026] was published on Zenodo in July 2026. It contains 15-minute smart-meter measurements from 2,447 residential installations in the canton of Zurich, Switzerland, for the years 2023 and 2024. Each installation is an apartment, a single-family house, a heat pump, common areas of an apartment building or a similar object. The file records active energy withdrawn from the grid, active energy injected into the grid, and reactive energy. The metadata file reports the installation type, the major loads connected (electric water heater, heat pump, storage or direct heating, EV charging station), the number of data points and participation in a pilot with new grid tariffs and automatic load control. [[T:t_swiss_vars]] lists the variables used here.

[[TAB:t_swiss_vars]]

The dataset differs from the UCI record in three ways that matter for the alert task. First, it covers many houses, so the experiment can measure how much the result depends on the house. Second, it measures energy at 15-minute resolution rather than at one minute. The within-interval shape, the sub-meter channels and the voltage therefore do not exist. The model sees only the interval means of active and reactive energy. Third, the houses are newer and are measured in 2023 and 2024, seventeen years after the UCI record. A recurring pattern in Swiss houses is the electric water heater, which is switched on by utility ripple control at fixed times of the day, so its peaks are regular. Houses without such a heater have peaks that come from cooking, washing and other appliances, which are more irregular and closer to the UCI house.

For the second experiment we select single-family houses that keep the task well defined. We exclude installations with a heat pump, storage heating or direct heating, because their load follows outdoor temperature and utility blocking schedules rather than household activity; installations with an EV charger or PV injection; houses whose device configuration changed during the period; and pilot participants with tariff-based or automatic load control. We keep houses with less than 2% missing intervals in 2023 and a complete record for 2023 and 2024. From the remaining 143 houses, 81 have an electric water heater and 62 do not. We take the ten houses with the most complete records in each group. For the group without a water heater we additionally require a 2023 peak level of at least 1.0 kW, so that the peaks are worth an alert, and at least 100 peaks in the test period. [[T:tsw_houses]] and [[T:tnw_houses]] list the twenty selected houses.

[[TAB:tsw_houses]]

[[TAB:tnw_houses]]

All selected houses have fewer than 0.1% missing intervals. Their test periods contain between 157 and 950 peak onsets per house, which is between 0.8 and 5.2 onsets per day. The mean load of the houses ranges from 0.4 to 2.0 kW and the peak level from 0.88 to 5.63 kW, so the absolute peak levels differ by a factor of six between houses. This is the reason for defining peaks relative to each house rather than by an absolute level.

## 3.2 Peaks and alerts as events

A 15-minute interval t is high if its mean power exceeds the peak level τ. The peak level is the q-th quantile of the 15-minute mean power over the training period, q = 0.90 in the main experiment, and it stays fixed for the validation and test periods. A peak is not the first interval above τ that happens to follow an ordinary fluctuation: before a peak begins, the house must have stayed below the level for a quiet time of Δ_{q} = 4 intervals, or one hour.

EQ: p_{t} > τ  (1)

EQ: a_{t} = 1 if p_{t-Δ_{q}+1} ≤ τ, …, p_{t} ≤ τ  (2)

EQ: o_{t} = 1 if p_{t} > τ and a_{t-1} = 1  (3)

Equation (3) defines the peak onset o_{t}. An onset is the only interval of a peak that matters for detection: once load is high and the peak is under way, an alert brings no new information. The quiet requirement prevents a peak that fluctuates around τ from being counted several times, and it also defines the state in which an alert is useful. The system is *armed* at t if a_{t} = 1, that is, if the previous hour was quiet. Alerts are sent only in armed intervals. This is the key difference from interval-wise scoring: an interval inside an ongoing peak is not an alerting opportunity and not a detection.

The alert system observes the data up to the end of interval t and computes a score s_{t}. If s_{t} ≥ θ and the system is armed, an alert is issued. The alert covers the next H intervals, t+1 to t+H, with H = 4, or 60 minutes. After an alert the system stays silent until the covered window has passed, so the intervals covered by alerts never overlap. Together with the q condition, this gives at most one alert per hour and a simple event-level precision: each alert either precedes an onset within its window or it is false.

The prediction target for classifiers is the window label

EQ: z_{t} = 1 if max(p_{t+1}, …, p_{t+H}) > τ  (4)

and the label for the lead-aware classifier is

EQ: z^{(15)}_{t} = 1 if max(p_{t+2}, p_{t+3}, p_{t+4}) > τ  (5)

Both labels are defined only for intervals with a complete target window. An interval is *eligible* for alerting if it is armed and its target window is complete, so the evaluation never counts an alert whose window runs into a data gap.

A forecast-based score is the largest of the four forecasts issued at t:

EQ: s_{t} = max(ŷ_{t,1}, ŷ_{t,2}, ŷ_{t,3}, ŷ_{t,4})  (6)

For the mean forecast, each ŷ_{t,h} estimates the conditional mean of p_{t+h}. A forecast is alert-worthy when any part of the coming hour is expected to cross τ, which is why the maximum is used rather than, for example, the last horizon.

## 3.3 Evaluation metrics

Let A be the set of alerts sent in the test period, O the set of peak onsets in that period, and t(s) the index of the alert whose window covers onset s. Event precision, event recall and the missed-peak rate are

EQ: P = (1/|A|) Σ_{t∈A} 1[an onset lies in t+1, …, t+H]  (7)

EQ: R = (1/|O|) Σ_{s∈O} 1[s is covered by an alert],  missed = 1 - R  (8)

EQ: F1 = 2 P R / (P + R)  (9)

The lead time of a detected onset is measured from the end of the alert interval to the start of the peak interval:

EQ: L(s) = 15 · (s - t(s) - 1) minutes  (10)

An alert sent at the last interval before the peak gives L = 0; an alert that covers a peak two intervals later gives 15 minutes, and so on up to 45 minutes for H = 4. The share of onsets flagged at least 15 and at least 30 minutes ahead is

EQ: R_{δ} = (1/|O|) Σ_{s∈O} 1[L(s) ≥ δ],  δ ∈ {15, 30}  (11)

We also report alerts per day and false alerts per day, because a resident experiences the number of messages as a rate, not as a ratio. Two interval-level measures appear only as diagnostics: average precision (AP) of the continuous score against the window label, and ROC AUC. They summarise the ranking of intervals but do not account for the alert rule, the minimum distance between alerts or the quiet requirement, and our conclusions rest on the event metrics.

Uncertainty of the event metrics comes from a weekly block bootstrap. The test period is split into weeks, 4,000 resamples of weeks are drawn with replacement, and precision, recall, R_{15} and F1 are recomputed on each resample. Weekly blocks preserve the day-to-day dependence of a single household, which an interval-level bootstrap would ignore. All intervals reported in the tables are 2.5% and 97.5% percentiles of this distribution.

## 3.4 Research questions

The four questions of Section 1 become four testable questions.

- **Q1 (threshold).** Does a threshold chosen on validation data improve detection of peak onsets relative to the physical threshold θ = τ? Prediction: because the mean forecast lies below the load during peaks, θ = τ should be conservative, with high precision and low recall.
- **Q2 (model).** Does a classifier trained on the peak label detect onsets better than a forecast followed by a threshold? Prediction from appliance monitoring [@jiangj2021]: the direct route may be better, but the forecast route carries lead-time information through the size of the forecast.
- **Q3 (time).** How much detection remains when an alert must arrive at least 15 or 30 minutes before the onset? Prediction from the noise of a single household: most detected onsets will be flagged only at the last interval.
- **Q4 (transfer).** Does the answer to Q1-Q3 hold on another house, a later period and a reduced measurement setup? The replay split, the ablation study and the Swiss houses test this question.

The next section describes the models, features and threshold procedures that answer these questions.

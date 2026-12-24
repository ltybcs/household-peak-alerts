# 6 Results

This section reports the experiments on the UCI household. Section 6.1 describes the data and the accuracy of the forecasts, Section 6.2 examines the effect of the alert threshold, Section 6.3 compares the models, Section 6.4 reports warning lead time and the peaks that are missed, Sections 6.5 to 6.7 give the ablation, sensitivity and robustness tests, and Section 7 reports the Swiss houses.

## 6.1 The data and the accuracy of the forecasts

[[F:fig02_dataset.png]] shows the distribution of the 15-minute mean power in the training period and the monthly mean load over the whole record. Most intervals lie between 0.1 and 1.5 kW. The peak level τ = 2.61 kW is far in the upper tail: a typical interval is less than half of it. The monthly mean follows a clear seasonal cycle between 0.3 and 1.9 kW, which is the reason why season enters the features. The peak level stays above every monthly mean, so peaks are short events in every month rather than a seasonal level.

[[FIG:fig02_dataset.png|UCI household record. (a) Distribution of 15-minute mean power in the training period 2007-2008 with the peak level τ = 2.61 kW (90th percentile). (b) Monthly mean power over the whole record; dotted lines mark the validation and test periods. Source: UCI dataset [@hebrail].]]

[[F:fig03_test_day.png]] follows one test day, 23 March 2010. The figure is not chosen to flatter the model: it is a day with three peak onsets and shows all outcome types at once. The model sends three alerts. The alert at 08:15 occurs one interval before the onset at 08:30, a lead time of zero. The alert at 14:15 precedes the onset at 15:15 by 45 minutes, the longest lead time that the 60-minute window allows. The onset at 19:30 arrives without warning: load jumps from a quiet evening level straight above τ. The alert at 22:30 is a false alarm. This mixture is what the metrics below measure.

[[FIG:fig03_test_day.png|One test day, 23 March 2010. 15-minute mean power, the peak level τ, the three peak onsets (circles) and the three alerts of the LightGBM forecast with the tuned threshold (triangles, shaded: covered windows). Lead times on this day: 0 minutes, 45 minutes and one missed onset; one alert is false.]]

[[T:t_forecast]] reports the accuracy of the forecasters and the bias at peaks. The LightGBM mean forecast has the lowest error at every horizon: 0.205 kW at 15 minutes and 0.433 kW at 60 minutes. Ridge regression is close behind with 0.228 and 0.458 kW. Persistence loses accuracy fast as the horizon grows, from 0.294 to 0.539 kW. The 90% quantile forecast has a much larger average error (0.384 to 0.849 kW), which is expected: it deliberately sits above the mean.

[[TAB:t_forecast]]

The last columns of [[T:t_forecast]] tell a different story. Over intervals whose true load is above the peak level, every mean forecast is far too low. The LightGBM mean forecast is 0.40 kW below the load 15 minutes ahead and 1.33 kW below it 60 minutes ahead; persistence is 0.59 and 1.40 kW below. The 90% quantile forecast is almost unbiased at peaks: +0.22 kW at 15 minutes and -0.25 kW at 60 minutes. [[F:fig04_forecast_error.png]] shows the same result graphically. This bias is the mechanism behind the threshold question of Section 6.2: a mean forecast trained to be right on average must cross the peak level early and often, otherwise it never alerts before a peak.

[[FIG:fig04_forecast_error.png|Forecast accuracy on the UCI test period. (a) Mean absolute error by horizon for four forecasters. (b) Mean bias (forecast minus load) over intervals whose true load exceeds τ. Negative values mean that the forecast underestimates load at peaks.]]

The interval-level ranking scores point in the same direction (Appendix B). The LightGBM classifier reaches an average precision of 0.491 and an ROC AUC of 0.892 on the eligible test intervals; the LightGBM forecast reaches 0.481 and 0.881. Persistence has an average precision of 0.236 and an AUC of 0.759, and climatology 0.188 and 0.774. The probability scores are also reasonably calibrated: the Brier score of the LightGBM classifier is 0.070, against 0.077 for logistic regression, 0.079 for the MLP and 0.109 for climatology. Good ranking, however, does not say at what score an alert should be sent, nor how many alerts a day that produces; those questions need the event metrics.

## 6.2 Effect of the alert threshold

[[T:t_rules]] compares four threshold rules for one trained model, the LightGBM forecast, and adds the lead-aware classifier. [[F:fig05_threshold_tradeoff.png]] shows the trade-off curve behind the table: as the threshold falls, recall rises and precision falls, and the volume of alerts grows quickly below about 2.2 kW.

[[TAB:t_rules]]

[[FIG:fig05_threshold_tradeoff.png|The LightGBM forecast under different alert thresholds on the UCI test period. (a) Event precision, recall and the share of onsets flagged at least 15 minutes ahead. Dotted lines mark the physical peak level (2.61 kW), the best-F1 threshold (2.28 kW) and the threshold chosen for early warnings (1.97 kW). (b) Number of alerts per day.]]

With the physical level θ = τ = 2.61 kW the system is cautious: precision is 0.743, but it finds only 54.2% of the 646 onsets, sends 1.43 alerts per day and only 0.37 false alerts per day. It flags 13.5% of onsets at least 15 minutes ahead and 3.7% at least 30 minutes ahead. Most of its alerts arrive at the last interval before the peak or not at all.

Choosing the threshold on validation data changes the balance in a predictable direction. With the best-F1 threshold of 2.28 kW, recall rises by 19.1 points to 73.2% and precision falls by 14.1 points to 0.602. Both changes are significant in the weekly block bootstrap: the mean difference in recall is +0.191 with a 95% interval of [+0.157, +0.226], and the mean difference in precision is -0.141 [-0.172, -0.111]. The event F1 rises from 0.627 to 0.661, a small but positive gain of +0.034 [+0.008, +0.061]. The number of alerts grows from 1.43 to 2.38 per day and false alerts from 0.37 to 0.95 per day. The early-warning share grows even more: the share of onsets flagged at least 15 minutes ahead rises from 13.5% to 27.7%, a difference of +14.3 points [+11.2, +17.8].

The other two rules locate the ends of the dial. A budget of two alerts per day (threshold 2.45 kW) gives precision 0.672, recall 0.639 and 20.0% of onsets flagged 15 minutes ahead. A threshold tuned for early warnings (1.97 kW) raises the share of onsets flagged 15 minutes ahead to 39.8% and recall to 84.7%, but precision falls to 0.458 and the system sends 3.62 alerts per day, almost two of them false. The choice of θ is therefore not a technical detail. The same model, with the same features and training, moves from 1.4 to 3.6 alerts per day and from 13.5% to 39.8% early warnings depending on one number.

The lead-aware classifier shows what training for early warning buys. Trained on the label z^{(15)}_{t}, it reaches 34.5% of onsets flagged 15 minutes ahead at a precision of 0.489 when tuned for F1, and 37.9% at a precision of 0.450 when tuned for the early-warning rule. Relative to the ordinary LightGBM classifier it adds 10.1 points of early warnings [+6.7, +13.5] and loses 14.0 points of precision [-16.4, -11.6] and 9.8 points of F1 [-0.118, -0.079]. It moves along the same trade-off curve as a lower threshold on the forecast, and it does not leave the curve.

## 6.3 Comparison of the models

[[T:t_main]] and [[F:fig06_model_comparison.png]] summarise all nine models with the tuned thresholds. Gradient boosting leads. The LightGBM forecast reaches an event F1 of 0.661 [0.636, 0.685], the LightGBM classifier 0.651 [0.620, 0.680], and their difference is 0.010 with a bootstrap interval of [-0.013, +0.033]: the two routes cannot be separated on F1. The LightGBM forecast finds more onsets (+5.7 points of recall [+2.9, +8.8]) at a lower precision (-2.7 points [-5.2, -0.2]) and flags slightly more onsets early (+3.3 points [+1.0, +5.5]). The 90% quantile forecast follows with F1 0.602.

[[TAB:t_main]]

[[FIG:fig06_model_comparison.png|All models on the UCI test period with thresholds tuned for the best event F1. (a) Event F1 with 95% weekly block bootstrap intervals. (b) Share of onsets flagged at least 15 minutes ahead.]]

The gap to the other families is clear. The LightGBM forecast beats logistic regression by 0.142 in F1 [+0.109, +0.175], Ridge regression by 0.146 [+0.119, +0.175] and persistence by 0.264 [+0.234, +0.293]. The MLP classifier (F1 0.508) is indistinguishable from logistic regression (0.519) on these data. This ordering agrees with the result of Inala and Manojkumar [@inala2025] for home energy management data, where gradient boosting was also the most effective of nine learners, while the shallow models do not profit from their flexibility.

The simple baselines are useful for one thing: they show what part of the alert quality comes from the calendar. Climatology reaches the highest early-warning share of all models, 40.2% of onsets flagged 15 minutes ahead, but it sends 5.8 alerts per day and its precision is 0.204. Persistence flags 24.3% early with precision 0.307 and F1 0.397. A clock-based system can therefore warn early about the hours at which peaks usually happen, and it pays for this with false alarms on days when the house does not follow its usual pattern. A useful alert system must beat the clock, not only beat the naive forecast.

## 6.4 Warning lead time and missed peaks

[[F:fig07_lead_distribution.png]] splits the 646 test onsets by the lead time of the first alert that covers them, for the LightGBM forecast with the tuned threshold. Of the onsets, 27.7% are flagged at least 15 minutes ahead (17.0% at 15 minutes, 6.7% at 30 minutes, 4.0% at 45 minutes). Another 45.5% are flagged at zero minutes: the alert arrives at the interval directly before the peak. The remaining 26.8%, or 173 onsets, are missed. For a resident, only the first group leaves time to move an appliance or to pause a flexible load. For the second group, an alert is still a notification that the load is about to be high, but the only reaction that remains is a controller that can interrupt a running load.

[[FIG:fig07_lead_distribution.png|Distribution of warning lead time for the 646 onsets of the UCI test period (LightGBM forecast, tuned threshold). A lead time of 0 minutes means that the alert was sent at the interval directly before the peak onset.]]

[[T:t_lead]] and [[F:fig08_missed_peaks.png]] explain why some peaks are seen early and others never. The three groups differ in their starting point and in the size of the jump. Missed peaks start from the lowest load (median 1.46 kW before the onset) and jump the furthest (median 1.72 kW in one interval). Peaks flagged at zero minutes start at 1.79 kW with a jump of 1.42 kW. Peaks flagged early start from 2.11 kW and rise only 0.98 kW. A high base load means that the peak is built from several appliances that are already running or switched on in sequence; the forecast can see the accumulation and warn. A single large appliance switched on after a quiet evening gives no signal until it is already on. Missed peaks also last longer (median 30 minutes, against 15 minutes in the other groups), because a large appliance that starts from a low base typically stays on for several intervals.

[[TAB:t_lead]]

[[FIG:fig08_missed_peaks.png|Peak onsets grouped by the outcome of the alert system (LightGBM forecast, tuned threshold). (a) Load in the interval before the onset. (b) Rise into the first peak interval. Boxes show the interquartile range, the line the median and the whiskers extend to 1.5 times the interquartile range; outliers are not drawn.]]

This asymmetry has a practical consequence. Earlier warnings cannot be produced by tuning alone for the missed group: the information is not in the recent load. It may be in the calendar, in appliance patterns or in signals that the house is about to use a heavy load, such as a water heater or a heat pump schedule. Section 7.1 shows exactly such a case in the Swiss data.

## 6.5 Feature importance and ablation

[[F:fig09_feature_importance.png]] shows the fifteen features with the largest total gain in the LightGBM classifier. The two within-interval shape features dominate: the last minute of the interval (total gain 193 thousand) and the maximum minute (47 thousand) are the strongest single features. The current load, the kitchen sub-meter, the weekly mean at the same time of day, the hour and the rolling maximum follow.

[[FIG:fig09_feature_importance.png|The fifteen features with the largest total gain in the LightGBM classifier trained on the main split.]]

[[T:t_ablation]] removes one feature group at a time, and [[F:fig10_ablation.png]] plots the result. Removing the sub-meters costs the most: event F1 falls from 0.641 to 0.520, a drop of 0.12, while recall falls from 0.639 to 0.574. Removing the within-interval shape costs 0.027 of F1 (0.614). Removing calendar, previous days or voltage and reactive power costs almost nothing in F1 (0.639, 0.638 and 0.645). With lagged load only, F1 is 0.419; adding the calendar raises it to 0.434. The early-warning share behaves differently: it is highest for the reduced sets (31.0% with lagged load and calendar, 26.9% with lagged load only) and lowest for the full model (22.6%). Calendar and slowly varying features push scores up at the hours when peaks usually occur, which produces more early flags and more false alarms; the within-interval shape sharpens the timing.

[[TAB:t_ablation]]

[[FIG:fig10_ablation.png|Feature ablation with the LightGBM classifier on the UCI test period, mean over three seeds. (a) Event F1. (b) Share of onsets flagged at least 15 minutes ahead.]]

The dominant role of the sub-meters is a warning for any application of this method to a real house. Most houses have only one meter, as the Swiss houses of Section 7. The ablation predicts that a main-meter-only house will lose about 0.12 of F1, and the Swiss experiment in Section 7 shows whether this prediction holds.

## 6.6 Sensitivity to peak definition and horizon

[[T:t_sens]] and [[F:fig11_sensitivity.png]] vary two design choices. With a lower peak quantile q = 0.85 (τ = 2.16 kW) the peak state covers 11.3% of eligible test intervals; with q = 0.95 (τ = 3.28 kW) it covers 4.4%. A horizon of two intervals (30 minutes) covers a peak state of 4.5%, and a horizon of eight intervals (120 minutes) covers 15.0%.

[[TAB:t_sens]]

[[FIG:fig11_sensitivity.png|Sensitivity of the event F1 to (a) the alert horizon H and (b) the peak quantile q, for three models with thresholds tuned on validation data.]]

The ranking of the models is stable across settings: the LightGBM classifier has the highest F1 in every row, followed by logistic regression and persistence. The absolute level moves with the rarity of the event. A rarer peak (q = 0.95) lowers the classifier F1 from 0.651 to 0.519; a longer horizon raises it to 0.696 and the early-warning share to 47.1%, because the same alert can cover an onset that arrives up to two hours later. The persistence baseline gains the same way (F1 0.503 and 39.9% early warnings at H = 120 minutes). This is the expected effect of a longer window: had the horizon been set in advance, as in the office study of Komatsu and Kimura [@komatsu2020], the detection rate would look better and the lead time would be less precise. The 60-minute horizon is a compromise between useful notice and sharp timing, and the results depend strongly on it: the early-warning share of the same model changes from 15.0% to 47.1% between the two horizons.

## 6.7 Robustness: random seeds and the replay split

The four stochastic models were trained with five random seeds. [[T:t_seeds]] shows a clear difference between the metrics. The event F1 is stable: the LightGBM forecast has a mean F1 of 0.658 with a standard deviation of 0.002 and a range of 0.654 to 0.661, and the LightGBM classifier has a mean of 0.643 with a standard deviation of 0.008. Recall and early warnings vary much more. For the LightGBM forecast, recall ranges from 66.3% to 73.2% (mean 70.3%) and the early-warning share from 22.3% to 27.7% (mean 25.4%). The main run of Sections 6.2-6.4 uses seed 0, which reaches F1 0.661, recall 73.2% and 27.7% early warnings: it is close to the mean in F1 and at the favourable end of the seed range in recall and early warnings. The lead-aware classifier has a mean F1 of 0.548 and the MLP 0.517. Differences between models that exceed about 0.02 of F1 are therefore larger than seed noise, and the ranking of the boosters versus the linear models is safe. The gap between the LightGBM forecast and the classifier is 0.010 in the main run and 0.015 between seed means, comparable to the seed spread of the classifier.

[[TAB:t_seeds]]

[[T:t_replay]] repeats the whole protocol with every split moved one year earlier: training 2006-2007, validation 2008, test 2009. All eight models keep their relative positions. The LightGBM forecast reaches F1 0.652 with precision 0.618 and recall 0.689, flags 25.1% of onsets 15 minutes ahead and sends 2.23 alerts per day. The LightGBM classifier reaches F1 0.606 with recall 0.738 and 33.6% early warnings. Ridge reaches 0.517, persistence 0.417 and climatology 0.338. The main results are therefore not an artefact of the particular choice of 2010 as the test year, but two claims of Sections 6.2 and 6.3 do not repeat. On the 2009 test year the forecast is better than the classifier by 0.045 [0.028, 0.064] of F1, and the classifier flags 8.5 points more onsets 15 minutes ahead (33.6% against 25.1%); the equivalence of the two routes therefore holds on the 2010 split only. The gain in F1 from tuning the forecast threshold is +0.015 [-0.005, +0.036] in the replay, which does not confirm the +0.034 of the main split, while the gain in recall (+13.5 points) and in early warnings (+11.6 points) does repeat. What is stable across both splits is the larger pattern: gradient boosting is clearly better than linear models and persistence, the threshold choice changes recall and precision by 13 to 20 points, and about a quarter to a third of onsets can be flagged 15 minutes early at a precision between 0.51 (classifier, 2009) and 0.62 (forecast, 2009).

[[TAB:t_replay]]

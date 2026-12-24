# 7 Results on the Swiss Houses

The second experiment repeats the protocol on twenty single-family houses from the Swiss smart-meter record. The houses are divided into ten with an electric water heater (group A) and ten without (group B). The test period is July to December 2024 for every house. The measurement is a single 15-minute meter, so the sub-meters, voltage, current and within-interval shape of the UCI study do not exist here: the model works with 40 main-meter features, as listed in [[T:t_features]]. This section answers Q4 of Section 3.4: does the picture of Sections 6.2-6.4 survive a change of house, period and measurement setup?

## 7.1 Two households in the data

[[F:fig12_swiss_houses.png]] introduces the houses. Panel (a) shows 1 July 2024 in house 167251, which has an electric water heater. The heater, switched by utility ripple control, creates a plateau between 1.4 and 1.9 kW from about 07:00 to 21:00, with a large evening peak at 23:45. The day has four peak onsets: 11:30, 16:15, 20:30 and 23:45. The LightGBM forecast sends six alerts and covers all four onsets: three alerts arrive 45 minutes ahead of the onset (10:30 for 11:30, 19:30 for 20:30, 22:45 for 23:45), one at zero minutes (16:00 for 16:15), and two alerts (17:30 and 18:30) are false. A day like this is why the Swiss houses look different from the UCI house: the peaks repeat at the same times and are built from a load that rises from a visible base.

[[FIG:fig12_swiss_houses.png|Swiss houses. (a) 15-minute mean power of house 167251 on the first test day, 1 July 2024: peak level τ = 1.58 kW, four peak onsets (circles) and six alerts of the LightGBM forecast with the tuned threshold (triangles). (b) Peak level and mean load in the test period for the twenty houses, sorted by peak level within each group.]]

Panel (b) of [[F:fig12_swiss_houses.png]] compares the houses. Peak levels τ range from 0.88 to 5.63 kW in group A and from 1.04 to 3.61 kW in group B; the mean load ranges from 0.4 to 2.0 kW in both groups. Houses with an electric water heater do not have lower or higher peak levels than houses without one: the median peak level is 2.09 kW in group A and 2.43 kW in group B. The two groups are similar in average size and differ in the regularity of their peaks. [[T:tsw_houses]] and [[T:tnw_houses]] give the full detail per house. In group A the test period has 172 to 812 onsets per house (0.9 to 4.4 per day); in group B it has 157 to 950 (0.8 to 5.2 per day). The peak state covers from 3.6% to 18.8% of test intervals in group A and from 3.9% to 36.0% in group B, the highest value being house 188093, where more than a third of the test intervals belong to a peak window.

## 7.2 Houses with an electric water heater

[[T:tsw_main]] gives the per-house results for the LightGBM forecast, the LightGBM classifier, persistence and the forecast with the physical threshold θ = τ. [[F:fig13_swiss_f1.png]] plots the same numbers.

[[TAB:tsw_main]]

[[FIG:fig13_swiss_f1.png|Event F1 per house on the Swiss test period (July-December 2024) with thresholds tuned on the first half of 2024. (a) Ten houses with an electric water heater. (b) Ten houses without an electric water heater. Houses are numbered in the order of the house tables in Section 3.1.2.]]

The mean event F1 over the ten houses is 0.596 ± 0.193 for the LightGBM forecast and 0.611 ± 0.179 for the LightGBM classifier. Persistence reaches 0.389 ± 0.182. The mean share of onsets flagged at least 15 minutes ahead is 46.1% for the forecast, 44.9% for the classifier and 30.7% for persistence. Both model families therefore reproduce the ranking of the UCI study within the house.

The spread between houses is much larger than anything seen in the UCI experiments. House 122669 reaches an F1 of 0.946 with precision 0.925 and recall 0.969. It has 812 onsets in the test period, the most active water heater of the group, and both models trace it well. Houses 167251, 152807, 197424, 172531, 199529 and 126661 give F1 values between 0.47 and 0.75 for the two LightGBM models. At the other end, house 130663 exposes a weakness of the threshold rule. Its validation half-year led to a very low forecast threshold, so the forecast finds 94.1% of onsets but sends 14.3 alerts per day, of which only 10.4% are correct; its F1 is 0.188. The classifier on the same house also falls to 0.208. With the physical threshold θ = τ the forecast sends no alerts at all, because for this house the forecast never reaches its own peak level of 2.42 kW. Neither route works well on house 130663, and the difference between a tuned threshold and the physical level is the difference between too many alerts and none. House 174647 shows the opposite extreme of a low threshold: its peak level is only 0.88 kW, peaks occur several times a day, and only 13.2% of onsets are flagged 15 minutes ahead.

Across all ten houses, the pooled estimates are: precision 0.449, recall 0.688, event F1 0.544 and 47.3% of onsets flagged 15 minutes ahead for the tuned forecast; precision 0.598, recall 0.628, F1 0.613 and 46.1% early warnings for the classifier; and precision 0.779, recall 0.495, F1 0.605 and 34.9% early warnings for the forecast with θ = τ. The pooled forecast sends 3.64 alerts per day and the classifier 2.50. Pooling gives more weight to the houses with many onsets; house 122669 alone contributes 812 of the 4,372 onsets. The tuned forecast is therefore dominated by houses where it over-alerts, which is why its pooled F1 (0.544) is below its average per-house F1 (0.596) and below the classifier.

## 7.3 Houses without an electric water heater

[[T:tnw_main]] and panel (b) of [[F:fig13_swiss_f1.png]] report group B. Without the scheduled water heater the mean F1 is lower: 0.490 ± 0.164 for the LightGBM forecast, 0.506 ± 0.186 for the classifier and 0.364 ± 0.103 for persistence. In pooled terms the forecast reaches precision 0.397, recall 0.624 and F1 0.485, and the classifier precision 0.386, recall 0.641 and F1 0.482. Both send 3.7 to 3.9 alerts per day and 2.2 to 2.4 false alerts per day, almost twice the alert volume of the pooled classifier in group A.

[[TAB:tnw_main]]

The best houses are again the ones where the models beat persistence by a wide margin: house 139410 reaches F1 0.729 for the forecast and 0.767 for the classifier, house 191701 0.653 and 0.644. House 188093 reaches only 0.589 even though it has the largest peak state and the most onsets (950); its peaks are frequent and long, which makes precision hard. The worst cases repeat the pattern of group A with different outcomes. House 132967 has F1 0.173 for the forecast at precision 0.104, and its classifier sends 9.0 alerts per day with F1 0.114; house 132256 has a peak level of 3.61 kW, the highest of the study, and the forecast never reaches it: θ = τ sends no alerts, the tuned forecast reaches F1 0.341 and the classifier 0.376. In house 142999 the physical threshold fires only 35 times in the test period, with precision 0.657 and recall 0.040, while the tuned models reach F1 0.470-0.508.

The share of early warnings is high in this group as well: 40.6% pooled for the forecast, 44.6% for the classifier and 34.5% for persistence; the mean per-house share is 37.7% ± 15.4 for the forecast. The absence of a water heater does not return the houses to the UCI pattern of 27.7%. Two properties of the Swiss data are more likely explanations than the heater itself. First, at 15-minute resolution a short spike occupies one interval, and an onset from a low base with a one-interval jump is hard to flag early in any house; the occasions when an alert can arrive earlier are those when load builds up over several intervals, and such build-ups appear in both groups. Second, the peaks here are defined against the 90th percentile of a single year and tested in the next half-year, so the events are more frequent and often broader than in the UCI test year.

## 7.4 All models pooled over houses

[[T:tsw_models]] and [[T:tnw_models]] list all seven models pooled over the ten houses of each group, and [[F:fig14_swiss_models.png]] shows precision, recall, F1 and the early-warning share together.

[[TAB:tsw_models]]

[[TAB:tnw_models]]

[[FIG:fig14_swiss_models.png|Pooled alert results over the ten houses of each group with tuned thresholds. (a) Houses with an electric water heater. (b) Houses without one. FC = LightGBM forecast.]]

In group A the order is: LightGBM classifier 0.613, lead-aware classifier 0.593, Ridge forecast 0.551, LightGBM forecast 0.544, logistic regression 0.529, climatology 0.331 and persistence 0.321. In group B the linear models have a small edge: logistic regression 0.508, Ridge 0.500, LightGBM forecast 0.485, LightGBM classifier 0.482 and the lead-aware classifier 0.447, against persistence 0.384 and climatology 0.324. The differences among the five learned models are modest and change order between the two groups. What is stable is the distance to the two baselines: every learned model beats persistence by 0.15 to 0.29 of F1 in group A and by 0.06 to 0.12 in group B, and beats climatology by at least 0.12 in group B and 0.20 in group A. The coarse conclusion of the UCI study holds on new houses and a new period: a model trained on recent load and calendar beats persistence and the clock, while the choice between boosting and linear models is less important than the features.

The early-warning columns demand more care. Climatology reaches 44.4% of onsets flagged 15 minutes ahead in group A and 48.2% in group B, as high as any learned model, but it does so with 5.7 and 6.8 alerts per day and 4.4 and 5.3 false alerts per day: it flags almost every hour at which a peak may happen. Logistic regression reaches 48.5% in group A at 3.54 alerts per day and precision 0.443. The LightGBM classifier reaches 46.1% and 44.6% at 2.50 and 3.91 alerts per day with precision 0.598 and 0.386. Among models with comparable alert volume, the classifier dominates. The lead-aware label adds almost nothing on the Swiss houses (pooled early share 46.8% against 46.1% in group A, 48.3% against 44.6% in group B, with lower F1 in both groups), whereas it added ten points on the UCI house. When the timing of peaks is largely set by the clock and by the previous days, the standard classifier already learns it; when peaks depend on irregular appliance use, forcing the label to look further ahead only moves the operating point.

## 7.5 Threshold rules on the Swiss houses

[[T:tsw_rules]] and [[T:tnw_rules]] compare the threshold rules in pooled form.

[[TAB:tsw_rules]]

[[TAB:tnw_rules]]

The main difference from the UCI house is the behaviour of the default thresholds. The forecast with θ = τ yields the best pooled F1 in group A (0.605 at precision 0.779, 1.51 alerts per day) and the classifier with probability 0.5 gives 0.638 at precision 0.733, 1.83 alerts per day. Tuning the forecast threshold for F1 on the first half of 2024 lowers its pooled F1 to 0.544 and raises the alert volume to 3.64 per day and false alerts to 2.01 per day. In group B the picture is closer to the UCI result: the tuned forecast (F1 0.485) and tuned classifier (0.482) beat the defaults (θ = τ: 0.399; probability 0.5: 0.428), but at 3.7 to 3.9 alerts per day.

The reason for the reversal in group A is visible in the per-house rows of [[T:tsw_main]]. A threshold tuned on one half-year captures the level of the forecast in that half-year. Between January-June and July-December the level of the forecast can shift, for example because the water heater schedule or the occupancy changes. The tuned threshold then sits too low in the test period and the system over-alerts in individual houses, as in house 130663. The physical threshold does not adapt at all, and it fails in the opposite direction on houses whose forecast never reaches the peak level (houses 130663 and 132256). Neither default nor tuned threshold is uniformly safe. A practical design would combine them: start from the probability threshold or the physical level, and monitor the alert rate during operation, moving the threshold only when the observed rate departs from the expected one.

## 7.6 What transfers to new houses

The Swiss experiment answers Q4 in three parts.

First, the qualitative ranking transfers. Models trained on recent load, lagged days and calendar beat persistence and climatology on all twenty houses in pooled F1, and the distance between the learned models and the baselines is large relative to the difference between the learned models. The forecast route and the classification route remain equivalent; on the UCI house the forecast was marginally ahead, on the Swiss houses the classifier is ahead in group A and the linear models in group B. The lead-aware label, an important gain on the UCI house (+10.1 points of early warnings), becomes neutral on the Swiss houses.

Second, the absolute performance is lower than on the UCI house. The best pooled F1 is 0.613 in group A and 0.508 in group B, against 0.661 on the UCI test period. This is close to the value predicted by the ablation on the UCI data: without the sub-meters, the LightGBM classifier reached an F1 of 0.520. A single meter at 15-minute resolution loses about as much as the ablation says it should lose.

Third, the early-warning question has a different answer. On the UCI house 27.7% of onsets were flagged 15 minutes ahead at precision 0.60. On the Swiss houses the share is 40-47% at precision 0.40-0.60. The Swiss household peaks are more predictable from the clock and from the previous days, but their warning is less precise: at a given alert volume, the classifier in group A gives 46% early warnings at precision 0.60, while persistence gives 29% at precision 0.22. The gain from a learned model is thus concentrated in precision at similar or higher recall. For a resident, this means the Swiss-style system with a classifier and a probability threshold of 0.5 would send about two alerts per day and cover half of the peaks at 45 minutes of notice or less. The UCI-style house, with irregular peaks from single appliances, gives more precise alerts but fewer of them arrive early.

Finally, the house-to-house spread (F1 from 0.17 to 0.95) shows that a single average number hides the behaviour of an individual household. A field system has to be calibrated and monitored per household, and the pooled metrics of a grid operator are not the same as the experience of a resident.

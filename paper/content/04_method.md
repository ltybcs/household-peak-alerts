# 4 Methodology

This section describes the features, the two routes that lead from data to an alert score, and the way thresholds are selected. All models share the same features, the same event definition and the same alert rule, so only the score changes between them.

## 4.1 Features

Every feature is computed at the end of interval t from data that are already observed, and predicts intervals t+1 to t+4. This is the single most important rule against leakage: no feature reads a value that belongs to the future. [[T:t_features]] lists the groups and [[T:t_feature_list]] in Appendix A gives the full list with the importance of each feature.

[[TAB:t_features]]

**Recent load.** The mean power of the current interval and of the previous eight intervals is available, together with the values 3 and 4 hours back. Differences over one interval and over four intervals, p_{t} - p_{t-1} and p_{t} - p_{t-4}, give the model the current upward trend. A rise in the last few minutes is the clearest sign that an appliance was just switched on.

**Rolling summaries.** The rolling mean and maximum over 4, 16 and 96 intervals summarise the last hour, the last four hours and the last day. The maximum over the last hour matters for peaks, because it shows that the house has recently carried a heavy load and may do so again.

**Sub-meters, voltage and reactive power.** The three sub-meter channels and their one-hour means show which part of the house is drawing power. A rising kitchen channel points to cooking, a rising laundry channel to a washing cycle. Reactive power and voltage complete the electrical state of the house. These ten features exist only in the UCI data.

**Within-interval shape.** Three numbers describe the minutes inside interval t: the largest minute value, the standard deviation across the minutes and the last minute of the interval. They are the latest available information when the forecast is issued at the end of the interval. A high last minute means the interval ended at full power, and the next interval starts from there.

**Previous days.** At the moment the forecast is issued, the value of the load 30, 45 or 60 minutes later is known for the same clock time on the previous day and seven days ago, because those days are in the past. We use the same clock time yesterday (d1), seven days ago (d7) and the mean over the last seven days (wk_mean_h1 to wk_mean_h4) for each of the four horizons. The weekly mean is a simple estimate of the typical load at that time of day and day type.

**Calendar.** The clock time at which the forecast is issued, encoded as sine and cosine, the weekday, a weekend flag and the position of the day in the year describe the daily and seasonal rhythm of the house.

For the Swiss houses the features are reduced to five groups: recent load, rolling load, reactive power, previous days and calendar. The total is 40 features. This is exactly the setting of a house with a single meter at the connection point.

## 4.2 Forecast route

A forecaster produces four values ŷ_{t,1} to ŷ_{t,4} and the alert score is their maximum, equation (6). We use four forecasters.

**Persistence** sets every horizon equal to the current load, ŷ_{t,h} = p_{t}. It is the standard naive baseline for very short horizons and it is hard to beat for 15 minutes in a single house [@haben2021].

**Ridge regression** fits one linear model per horizon:

EQ: ŷ_{t,h} = w_{h}^{T} φ(x_{t}) + b_{h}  (12)

where φ(x_{t}) is the feature vector with numerical features standardised and hour and weekday one-hot encoded. The weights minimise the squared error plus an L2 penalty:

EQ: min_{w,b} Σ_{t} (p_{t+h} - w^{T} φ(x_{t}) - b)^{2} + α ||w||^{2}  (13)

with α = 10. Median imputation of missing features is fitted inside the pipeline on training data only.

**LightGBM mean forecast** fits gradient-boosted decision trees [@ke2017] to the squared error, one model per horizon. The prediction is an additive sum of trees, and each new tree corrects the residual of the previous ones. With learning rate 0.03, 31 leaves and early stopping on a held-out block of the training period, the model can follow the nonlinear dependence of load on recent values, sub-meters and clock time.

**LightGBM 90% quantile forecast** uses the quantile loss instead of the squared error:

EQ: ρ_{α}(y, ŷ) = max(α (y - ŷ), (α - 1)(y - ŷ)),  α = 0.9  (14)

A quantile forecast is systematically higher than a mean forecast when the distribution of future load is skewed upward, which it is in a single house. In alert terms, a quantile forecast should cross the peak level more often than the mean forecast, and therefore find more onsets at a lower threshold [@lemos2021;@botman2025].

Two further simple forecasts, the load at the same time yesterday and the weekly mean profile, are not used for alerts but appear in the accuracy table. They show how much of the alert quality comes from the calendar alone.

## 4.3 Classification route

A classifier estimates the probability of the event directly and the score is that probability.

**Logistic regression** models the window label z_{t} as

EQ: s_{t} = σ(w^{T} φ(x_{t}) + b),  σ(u) = 1 / (1 + e^{-u})  (15)

with L2 regularisation and the same preprocessing as Ridge.

**MLP classifier** is a small neural network with two hidden layers of 64 and 32 units, ReLU activations and L2 weight decay. It is trained with early stopping on the training period.

**LightGBM classifier** uses the binary objective on z_{t} with the hyperparameters of the regression model.

**Lead-aware classifier** is the same LightGBM classifier trained on z^{(15)}_{t}, equation (5). During training it receives no credit for a peak that starts in the next interval without warning, which should push its score to rise one or two intervals earlier. After training it is used with exactly the same alert rule and threshold selection as every other model, so the comparison isolates the effect of the training label.

The comparison between the routes follows the question raised by Jiang et al. [@jiangj2021] for appliance on/off detection. A classifier asks "will there be a peak in the next hour" and is free to put its probability mass where it helps the decision. A forecaster asks "how much power will the house draw" and the alert rule later decides when that quantity is high enough. The second route answers a different question but produces a quantity in kW, which in a real system is easier to explain to a resident than a probability.

## 4.4 Alert threshold and rules

A score alone does not decide. The threshold θ is chosen on the validation period for one of three rules and then applied once to the test period.

**Rule F1** selects the threshold that maximises the event F1 on the validation period:

EQ: θ_{F1} = argmax_{θ} F1_{val}(θ)  (16)

**Rule "lead"** maximises the F1 of early warnings, counting only onsets at least 15 minutes after the alert as hits:

EQ: θ_{lead} = argmax_{θ} F1^{(15+)}_{val}(θ)  (17)

**Rule "budget"** maximises recall under an alert budget of two notifications per day on validation data:

EQ: θ_{budget} = argmax_{θ} R_{val}(θ) subject to alerts/day_{val}(θ) ≤ 2  (18)

For the two forecast-based rules the threshold has a physical meaning in kW: it is the forecast level at which the resident is warned. For the budget rule the level is chosen so that the household receives at most two messages per day. In all rules the threshold is searched over 180 quantiles of the validation scores between the 30th and 99.9th percentile. The test period is touched only once per rule, with the threshold fixed in advance.

The physical rule θ = τ serves as a reference: the alert system warns when the forecast itself says that the load will exceed the peak level. For classifiers the analogous natural default is a probability of 0.5. Both defaults are reported beside the tuned thresholds.

The result is a set of operating points of one model. A household that dislikes false alarms can move the threshold up; a household that dislikes missed peaks can move it down. The experiment with four rules shows what that dial can buy.

## 4.5 Uncertainty and robustness

Uncertainty is estimated with the weekly block bootstrap of Section 3.3. Differences between models or rules are reported as the bootstrap distribution of the paired difference, so the interval of the difference accounts for the fact that both systems were evaluated on the same weeks.

Robustness is tested in four ways. First, the whole experiment is replayed with every split moved one year earlier: training 2006-2007, validation 2008, test 2009. Second, the four stochastic models (LightGBM forecast, LightGBM classifier, lead-aware classifier and MLP) are trained with five random seeds. Third, the features are ablated group by group. Fourth, the peak quantile q and the alert horizon H are varied, which changes how rare a peak is and how much notice an alert can give. The Swiss experiment repeats the whole procedure on twenty other houses, as described in Section 5.5.

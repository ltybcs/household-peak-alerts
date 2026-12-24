# Appendix A. Alert Algorithm and Feature List

The alert system of Sections 3 and 4 is summarised here as a procedure, so that it can be re-implemented without reference to the code. The inputs are the 15-minute mean power series, the peak level τ, the quiet time Δ_{q} = 4, the alert horizon H = 4, the score sequence s_{t} and the threshold θ. The procedure produces the list of alerts and the event metrics of Section 3.3.

1. Aggregate the raw data to 15-minute intervals; accept an interval when at least 10 of its 15 minutes are valid.
2. Compute the peak level τ as the q-th quantile of the training load, q = 0.90. Mark high intervals p_{t} > τ.
3. Compute the armed flag a_{t}: the previous Δ_{q} intervals are all not high, equations (1)-(2).
4. Compute the onset flag o_{t}: the interval is high and the previous one is armed, equation (3).
5. Build the window label z_{t} and the earlier label z^{(15)}_{t}, equations (4)-(5). Mark an interval as eligible when it is armed and the last interval of its target window exists.
6. Compute the score s_{t} on eligible intervals: the maximum of the four forecasts (6) for the forecast route, the predicted probability for the classifier route.
7. Form the candidate alerts: eligible intervals with s_{t} ≥ θ.
8. Apply the alert rule: accept the first candidate, then the first candidate at least H intervals after the previous accepted alert. This leaves one alert per hour at most and non-overlapping windows.
9. Evaluate on the test period only: count alerts whose window t+1, …, t+H contains an onset (precision), onsets covered by any alert (recall), onsets covered by an alert at least 15 or 30 minutes before the onset (early warnings) and alerts per day.

The features of the UCI study are listed in [[T:t_feature_list]] with their meaning and their total gain in the LightGBM classifier. The Swiss models use the 40 main-meter features of [[T:t_features]]: recent load, rolling load, reactive power, previous days and calendar.

[[TAB:t_feature_list]]

# Appendix B. Complete Results Tables

[[T:t_all_rules]] lists every model and every threshold rule of the UCI experiment, including the probability threshold of 0.5 for classifiers and the three tuned rules for all forecasters and classifiers.

[[TAB:t_all_rules]]

[[T:t_swiss_perhouse]] gives the per-house detail behind [[T:tsw_main]] for the five main models on the houses with a water heater, and [[T:tnw_all]] gives the same per-house detail behind [[T:tnw_main]] for the houses without a water heater.

[[TAB:t_swiss_perhouse]]

[[TAB:tnw_all]]

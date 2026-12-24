# 5 Experimental Setup and Evaluation

The evaluation compares alert systems, not interval predictions. This section describes the data splits, the measures that prevent leakage, the hardware and software, and the protocol of the Swiss experiment.

## 5.1 Chronological splits and leakage protection

Time series cannot be split at random: a random split would train the model on Wednesday and test it on Tuesday of the same week. We divide the UCI record chronologically and never let a target window cross a boundary. [[T:t_splits]] lists the periods, the number of intervals and the peak statistics.

[[TAB:t_splits]]

The main split trains on data up to 31 December 2008 and tests on January to November 2010. Between training and test lies the validation year 2009, which is used only to choose the threshold. Training is itself divided in two blocks: the first 59,927 intervals fit the boosted trees, and the last four months, September to December 2008, serve as the stopping block for early stopping. The stopping block is therefore never used to fit weights; it only tells each forest when to stop adding trees. The peak level is the 90th percentile of the training load, τ = 2.61 kW, and it is computed from the training period only.

The test period starts on 1 January 2010 and ends on 26 November 2010, where the UCI record ends. It contains 31,669 intervals, of which 30,472 have enough valid minutes, 26,280 are eligible armed intervals with a complete target window, and 646 are peak onsets, or 1.96 onsets per day. The peak state (z_{t} = 1) covers 13.7% of valid test intervals and 8.2% of eligible ones; the raw exceedance share p_{t} > τ is 5.8%. The mean load of the test period is 1.06 kW. The validation year has 35,036 intervals and 791 onsets, and the training period has 71,639 intervals and 1,695 onsets.

Five rules protect the evaluation from data leakage:

- The peak level τ is fixed on training data only.
- An interval belongs to a split only when its whole target window lies inside that split: the last interval of the window must start before the split boundary. An interval whose window would cross a boundary is therefore excluded from both neighbouring splits.
- Every feature is computed at the end of interval t from values up to t; the calendar features describe the time at which the forecast is issued, which is t + 15 minutes.
- Imputation, standardisation and one-hot encoding are fitted inside each model pipeline on training data only.
- The threshold is chosen on validation data and applied once to the test period. The same threshold is used for all bootstrap resamples.

The replay split moves each boundary one year earlier: training 2006-2007, validation 2008 and test 2009. It has 36,503 training intervals, 755 validation onsets and 730 test onsets (2.00 per day). The peak level is 2.74 kW. The replay uses the same code and the same protocol; only the dates change.

## 5.2 Baselines and metrics

The models of Section 4 cover three levels of complexity. Persistence and climatology are naive baselines; the climatology score is the training frequency of the window label for each clock time and day type, as in [@botman2025]. Ridge regression, logistic regression and the MLP are linear or shallow nonlinear models. LightGBM in its forecast, quantile and classification variants represents gradient boosting [@ke2017]. The two variants of the peak label (z_{t} and z^{(15)}_{t}) test whether training for early warning changes the result.

The primary metric is the event F1 of the alert system on the test period with the tuned threshold (rule F1). Precision, recall, missed peaks, the share of onsets flagged at least 15 and 30 minutes ahead, alerts per day and false alerts per day complete the picture. Average precision and ROC AUC of the raw scores are reported only in Appendix B as a ranking diagnostic. All intervals come from the weekly block bootstrap with 4,000 resamples.

## 5.3 Hyperparameters and computing environment

Model settings are listed in [[T:t_hyper]]. They were fixed before the test period was evaluated and were not tuned on test data. LightGBM uses early stopping on the stopping block of the training period, so the number of trees is decided by the data without touching validation or test.

[[TAB:t_hyper]]

All experiments ran on one laptop with an Intel Core i7-12700H processor (14 cores, 20 logical threads), 32 GB of RAM and Windows 11 Pro. The code uses Python 3.14 with NumPy 2.5.3 [@harris2020], pandas 3.0.5, scikit-learn 1.10.0 [@pedregosa2011], LightGBM 4.7.0 [@ke2017] and Matplotlib 3.11 for figures. LightGBM was limited to two threads, so the timings below include no parallelism between models. The main split takes about 130 seconds for all nine models, the replay 120 seconds, the five-seed experiment about 320 seconds, the ablation about 270 seconds, the sensitivity analysis about 180 seconds and the bootstrap analysis 15 seconds. The Swiss experiment takes about 230 seconds per group of ten houses. The full study reproduces in about twenty-five minutes on this machine.

## 5.4 Code and reproducibility

The repository contains five parts. `src/common.py` loads the UCI file, builds 15-minute intervals, features, targets, alert rules and evaluation functions. `src/models.py` contains all models. `src/run.py` runs one part of the UCI study (`main`, `replay`, `seeds`, `ablate`, `sens`) and writes `results/<part>.json` together with a pickle of scores. `src/analyze.py` runs the weekly block bootstrap and the analysis of missed peaks. `src/replay_diff.py` repeats the bootstrap for the replay split and writes the paired differences to `results/replay_diff.json`. `src/swiss.py` repeats the protocol on the Swiss houses. `src/figures.py` and `src/figures_swiss.py` draw all figures of this paper. The directory `paper/` contains the manuscript sources, the scripts that build the tables and the document, and the reference list; every number in every table is generated from `results/*.json`, so the manuscript and the results files cannot drift apart.

To reproduce the study, install the versions in `requirements.txt`, place `household_power_consumption.txt` in `data/`, download the Swiss dataset from Zenodo [@kaiser2026] as `data/dataset.zip`, and run:

- `python src/run.py main`, then `replay`, `seeds`, `ablate`, `sens`;
- `python src/analyze.py` and `python src/replay_diff.py`;
- `python src/swiss.py ewh` and `python src/swiss.py noewh`;
- `python src/figures.py` and `python src/figures_swiss.py`;
- `python paper/make_tables.py` and `python paper/build_docx.py`.

The repository link is given in the Data and Code Availability statement.

## 5.5 Protocol of the Swiss experiment

The Swiss experiment repeats the whole procedure house by house. For each house the 15-minute active energy is converted to mean power in kW by dividing by 0.25 hours, and reactive energy to reactive power in kvar in the same way. The peak level is the 90th percentile of the house load in 2023. Training covers 2023, with January to August for fitting and September to December for early stopping. Validation covers January to June 2024 and the test period covers July to December 2024. The windows are assigned by the same rule as for the UCI data, local times are used for calendar features, and the time zone is Europe/Zurich.

Seven models are run on each house: persistence, climatology, Ridge forecast, LightGBM forecast, logistic regression, LightGBM classifier and the lead-aware classifier. The MLP classifier and the 90% quantile forecast are omitted to keep the runtime of twenty houses moderate; both were tested on the UCI data and neither changed the conclusions. The features are the 40 main-meter features of [[T:t_features]]. Thresholds are chosen per house on its validation half-year with the same rules and the same grid.

The results are reported in three ways. Per-house rows show what one household would experience. The mean across houses shows the typical behaviour of a house and how much houses differ. A pooled estimate sums the alerts and onsets of all ten houses before computing precision and recall; it answers the question a grid operator would ask about a group of houses, and it gives more weight to houses with many peaks. Since houses differ in size and in the number of peaks, neither summary replaces the other.

# Household peak demand alerts

Code, results and manuscript sources for the paper *Household Peak Demand Alerts From Short-Horizon Power Forecasts* (JISCA).

## Data

1. UCI Individual Household Electric Power Consumption: download `household_power_consumption.txt` from https://archive.ics.uci.edu/dataset/235 and place it in `data/`.
2. Swiss residential load profiles (Kaiser et al., 2026): download `dataset.zip` from https://doi.org/10.5281/zenodo.21398769 and place it in `data/`. The archive is read in streaming mode (`zipfile`) and is not unpacked; it contains `metadata.csv` and `smart_meter_data/<meter>.csv`.

## Environment

Python 3.14 on Windows 11 with the versions in `requirements.txt` (NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.10.0, LightGBM 4.7.0, Matplotlib 3.11.2, python-docx 1.2.0):

```
pip install -r requirements.txt
```

## Experiments

Run from this directory:

```
python src/run.py main      # train to 2008, thresholds on 2009, test 2010 (~130 s)
python src/run.py replay    # every split moved one year earlier, test 2009 (~120 s)
python src/run.py seeds     # five seeds for MLP, LightGBM classifier, lead-aware classifier, LightGBM forecast (~320 s)
python src/run.py ablate    # feature-group ablation (~270 s)
python src/run.py sens      # peak quantile q and alert horizon H (~180 s)
python src/analyze.py       # weekly block bootstrap, difference intervals, missed peaks (~15 s)
python src/replay_diff.py   # bootstrap differences for the replay split (test 2009) (~5 s)
python src/swiss.py ewh     # Swiss houses with an electric water heater (~230 s)
python src/swiss.py noewh   # Swiss houses without an electric water heater (~235 s)
```

Each command writes `results/<part>.json` (and a `.pkl` with scores for the UCI parts). Results are already present in `results/`. `results/seeds.json` holds five seeds for four models (LightGBM forecast, LightGBM classifier, lead-aware classifier, MLP); `results/replay_diff.json` holds the paired bootstrap differences for the replay split.

## Figures and manuscript

```
python src/figures.py          # figures/fig01..fig11 (UCI study)
python src/figures_swiss.py    # figures/fig12..fig14 (Swiss study)
python paper/make_tables.py    # paper/tables.json: all 28 tables from results/*.json
python paper/build_docx.py     # JISCA_Manuscript_Household_Peak_Demand_Alerts.docx in the parent folder
python paper/make_slides.py    # JISCA_Defense_Presentation.pptx (19 slides, speaker notes) in the parent folder
```

The manuscript sources are in `paper/content/*.md` plus `abstract.txt`, `keywords.txt` and `highlights.txt`. Every number in every table is generated from `results/*.json`, so the text and the result files cannot drift apart. `paper/refs.json` holds the 50 references with resolved bibliographic metadata (OpenAlex/Crossref, checked 2026); `paper/fetch_refs.py` regenerates the automatic part of it.

## Source files

| File | Purpose |
| --- | --- |
| `src/common.py` | UCI loading, 15-minute aggregation, features, targets, alert rule, event metrics |
| `src/models.py` | Persistence, climatology, Ridge, logistic, MLP, LightGBM forecasters and classifiers |
| `src/run.py` | UCI experiments (main, replay, seeds, ablate, sens) |
| `src/analyze.py` | Weekly block bootstrap, paired differences, analysis of missed peaks |
| `src/replay_diff.py` | Weekly block bootstrap for the replay split (forecast vs classifier, tuned vs physical threshold) |
| `src/swiss.py` | Swiss experiment: house selection, per-house folds, 15-minute features, pooled metrics |
| `src/figures.py`, `src/figures_swiss.py` | All figures of the paper |
| `paper/make_tables.py` | Tables from result files |
| `paper/build_docx.py` | JISCA Word manuscript from the markdown sources |
| `paper/make_slides.py` | Final defense presentation (python-pptx) with speaker notes |

## Headline results

`results/main.json` -> `models` -> `LightGBM forecast` -> `fixed` (threshold = peak level, 2.61 kW) and `f1` (threshold tuned on 2009, 2.28 kW): event F1 0.627 vs 0.661, recall 0.542 vs 0.732, precision 0.743 vs 0.602, share of onsets flagged at least 15 minutes ahead 13.5% vs 27.7% (646 onsets).
Over five seeds (`results/seeds.json`) the LightGBM forecast has mean F1 0.658 (SD 0.002), recall 70.3% (range 66.3-73.2%) and 25.4% early warnings (range 22.3-27.7%). In the replay split (`results/replay.json`, `results/replay_diff.json`) the forecast leads the classifier by 0.045 [0.028, 0.064] of F1, the classifier flags 8.5 points more onsets early, and the F1 gain from tuning the threshold is +0.015 [-0.005, 0.036].
Swiss houses: `results/swiss.json` and `results/swiss_noewh.json` -> `pooled` and `houses`.

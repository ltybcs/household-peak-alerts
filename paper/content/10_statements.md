# Declarations

## Ethics Statement

The study uses two openly licensed public datasets of electricity consumption. The UCI Individual Household Electric Power Consumption dataset is distributed by the UCI Machine Learning Repository for research use; the Swiss smart-meter dataset is published on Zenodo under a Creative Commons Attribution 4.0 licence. All meter identifiers in the Swiss data are anonymised by the data provider. No new measurements were collected, no personal data were processed, and no human participants were involved, so ethical approval was not required. The work does not evaluate or modify any live electricity service and makes no operational decisions for households.

## Conflict of Interest

The authors declare that they have no conflict of interest. No company or grid operator had any role in the study design, the analysis or the decision to publish.

## Funding

This research received no external funding. The computations were performed on the authors' own equipment.

## Author Contributions

D. Polezhaev: conceptualisation, methodology, software, formal analysis, writing of the original draft. D. Kylyshbekov: data curation, software, validation, visualisation, review and editing. D. Kossymzhanova: methodology, investigation, writing of the review and editing. All authors read and approved the final manuscript.

## Use of AI Tools

During the preparation of this work the authors used an AI-based coding assistant (Freebuff coding agent) to draft parts of the analysis code, the scripts that build the tables and the manuscript, and to edit the language of the text. The authors also used an AI assistant (Anthropic Claude) to review the draft, the code and the consistency of the numbers with the result files. The authors checked the generated code and text, re-ran the full pipeline, and verified every number in the tables against the result files. The authors take full responsibility for the content of the manuscript.

## Data and Code Availability

The UCI data are publicly available from the UCI Machine Learning Repository [@hebrail]. The Swiss smart-meter data are publicly available on Zenodo at https://doi.org/10.5281/zenodo.21398769 [@kaiser2026]. The analysis code, the result files from which every table and figure is generated, and the sources of this manuscript are available in the project repository: https://github.com/ltybcs/household-peak-alerts. The repository contains the experimental pipeline for both datasets (`src/`), the raw result files (`results/`), the figures (`figures/`), the scripts that build the tables and the manuscript (`paper/`), and a README with the exact commands that reproduce the study.

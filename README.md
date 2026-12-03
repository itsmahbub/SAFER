# SAFER: Security Assessment of DNN Fuzzing Literature via LLM-Assisted Expert Review

Artifacts for the paper **SoK: SAFER: Security Assessment of DNN Fuzzing Literature via LLM-Assisted Expert Review**. SAFER rates 44 DNN fuzzing papers as High, Medium, or Low on six security testing metrics.

## Contents

```text
.
├── codebook.json                # SAFER codebook (Table 2)
├── selection/                   # Literature selection records (Section 4.1)
├── venues.json                  # Venue types and ranks
├── llm_assessment_pipeline.py   # LLM-assisted evidence extraction (Section 3.2)
├── llm_responses/               # Raw LLM outputs
├── results/assessments.json     # LLM preliminary and final expert assessments
├── manual_validation/           # Independent expert assessments
└── analysis/                    # Scripts that produce the paper's tables and statistics
```

- **`codebook.json`**: for each metric, the description, coding guidance, and criteria for High, Medium, and Low.
- **`selection/`**: `initial.csv` holds the 591 candidate papers from the search. `screened.csv` holds the 180 papers that passed the venue and impact filter, and `snowballed.csv` the 43 snowballing candidates; both record the inclusion decision and reason. 38 + 6 papers are included.
- **`llm_responses/`**: one file per paper, metric, and model (`<paper key>-<metric>.chatgpt`, `.gemini`, or `.arbitrated`).
- **`results/assessments.json`**: keyed by paper. Each entry has the paper's metadata and taxonomy and, for each metric, four records with `value`, `why`, and `evidence`: the two evaluator outputs (`chatgpt`, `gemini`), the LLM preliminary assessment (`arbitrator`), and the final expert assessment (`manual`).
- **`manual_validation/`**: one spreadsheet per expert, with one tab per metric. Each row gives a paper's LLM evidence, rationale, and assessment, and the expert's independent assessment and note.

## Reproducing the Results

```bash
pip install -r requirements.txt
python analysis/table_3_final_assessments.py
```

Run each script from the repository root. The table scripts print LaTeX rows.

| Script | Output |
| --- | --- |
| `table_3_final_assessments.py` | Table 3 |
| `table_4_summary.py` | Table 4 and Figure 3 |
| `table_5_metrics_vs_design.py` | Table 5 |
| `taxonomy_distribution.py` | Category sizes in the Table 5 header |
| `table_6_metrics_vs_year.py` | Table 6 |
| `table_8_llm_human_agreement.py` | Table 8 |
| `table_9_assessment_llm_vs_human.py` | Table 9 |
| `venue_counts.py` | Table 10 |
| `evaluator_agreements.py` | Evaluator and arbitrator agreement (Section 3.2) |
| `expert_llm_agreement_analysis.py` | Expert-LLM disagreements (Appendix C) |
| `build_manual_validation_sheet.py` | Blank expert review spreadsheet built from `results/assessments.json` |

## Running the LLM Pipeline

The paper PDFs are not distributed. Place each in `papers/`, named exactly as its top-level entry in `results/assessments.json` plus `.pdf` (e.g., `He et al. - 2024 - Curiosity-Driven Testing for Sequential Decision-Making Process.pdf`); other PDFs are skipped. Set `OPENAI_API_KEY`, `GEMINI_API_KEY`, and `ANTHROPIC_API_KEY`.

```bash
python llm_assessment_pipeline.py --override
```

`--override` re-assesses papers that already have an LLM assessment. By default the pipeline reads the cached outputs in `llm_responses/`, which reproduce the LLM records in `results/assessments.json` without any API calls; the three variables must still be set, but any value works. Add `--no-cache` to query the models again. Expert (`manual`) records are kept.

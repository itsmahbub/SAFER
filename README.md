# SAFER: Security Assessment of DNN Fuzzing Literature via LLM-Assisted Expert Review

This repository contains the artifacts needed to independently verify the results reported in the paper:

> **SoK: SAFER: Security Assessment of DNN Fuzzing Literature via LLM-Assisted Expert Review**

SAFER assesses 44 DNN fuzzing papers (2017–2026) on six security testing metrics: Safeguard Bypass, Targeted Attack Discovery, Input Plausibility, Failure Reproducibility, Failure Diagnostics, and Attack Transferability. Each paper is rated High, Medium, or Low on each metric.

## Repository Structure

```text
.
├── codebook.json                  # SAFER codebook (paper Table 2)
├── llm_assessment_pipeline.py     # LLM-assisted preliminary assessment pipeline
├── llm_responses/                 # Raw LLM outputs, one file per paper, metric, and model
├── results/
│   ├── assessments.json           # LLM preliminary + final expert assessments
│   ├── assessments_author1.json   # Independent assessments of expert 1 (before discussion)
│   ├── assessments_author2.json   # Independent assessments of expert 2 (before discussion)
│   └── assessments_author3.json   # Independent assessments of expert 3 (before discussion)
├── selection/
│   ├── initial.csv                # 591 candidate papers from the literature search
│   ├── screened.csv               # 180 papers after the venue and impact filter
│   └── snowballed.csv             # 43 candidates from backward/forward snowballing
├── venues.json                    # Venue names, types, and ranks
├── analysis/                      # Scripts that generate the paper's tables
├── papers/                        # Paper PDFs (not distributed; see below)
├── requirements.txt
└── README.md
```

## Artifacts

### Codebook

**File:** `codebook.json`

Defines the six SAFER metrics. Each metric has a description, coding guidance, and the criteria for High, Medium, and Low support. Input Plausibility also defines N/A for fuzzers that intentionally generate unrealistic inputs; no paper in the corpus received it. The same codebook is given to the LLMs and used by the experts.

### Literature Selection

**Directory:** `selection/`

- `initial.csv` — the 591 candidate papers returned by the search, with year, venue, and citation count.
- `screened.csv` — the 180 papers that passed the venue and impact filter, each with venue rank, an `Included`/`Excluded` decision, and the reason. 38 are included.
- `snowballed.csv` — the 43 additional candidates found through snowballing, with the same columns. 6 are included.

The 38 + 6 included papers form the 44-paper corpus. `venues.json` maps each venue to its type and rank.

### LLM-Assisted Preliminary Assessment Pipeline

**File:** `llm_assessment_pipeline.py`

For each paper and each metric, the pipeline:

- Queries two evaluator LLMs independently (GPT-6.1 Terra and Gemini 3.8 Flash, default API parameters) with the full paper and the codebook entry for that metric.
- Requires each evaluator to return a rating, a rationale, and cited evidence from the paper.
- Accepts the rating when the two evaluators agree.
- Otherwise invokes an arbitrator LLM from a third provider (Claude Opus 5.5, reasoning effort set to high), which re-examines the paper, the codebook entry, and both evaluator outputs and returns its own rating, rationale, and evidence.

The model identifiers are set at the top of the file.

### Raw LLM Outputs

**Directory:** `llm_responses/`

One file per paper, metric, and model, named `<paper key>-<metric>.<model>`: 264 `.chatgpt` files, 264 `.gemini` files, and 51 `.arbitrated` files (one for each case where the evaluators disagreed). The pipeline reuses these files as a cache.

### Preliminary and Final Assessments

**File:** `results/assessments.json`

Keyed by paper. Each entry records the paper's short name, year, venue, citation count, and taxonomy (access level, mutation strategy, exploration strategy, oracle), plus four records per metric, each with `value`, `why`, and `evidence`:

- `chatgpt`, `gemini` — the two evaluator outputs.
- `arbitrator` — the LLM-assisted preliminary assessment: the arbitrator's output when the evaluators disagreed, otherwise their shared rating.
- `manual` — the final expert assessment after discussion.

All tables and findings in the paper are computed from the `manual` records.

### Independent Expert Assessments

**Files:** `results/assessments_author1.json`, `results/assessments_author2.json`, `results/assessments_author3.json`

Same structure as `assessments.json`. The `manual` records hold each expert's independent rating before discussion. These files are used to compute inter-expert agreement.

### Papers

**Directory:** `papers/`

The PDFs are not distributed. To re-run the pipeline, place each PDF in `papers/`, named exactly as its key in `results/assessments.json` plus `.pdf`.

## Analysis Scripts

Run every script from the repository root, for example `python analysis/table_4_summary.py`. The table scripts print LaTeX rows.

| Script | Output |
| --- | --- |
| `table_3_final_assessments.py` | Table 3: design taxonomy and final assessment of each fuzzer on the six metrics. |
| `table_4_summary.py` | Table 4: share of papers rated High, Medium, or Low on each metric. |
| `table_5_metrics_vs_design.py` | Table 5: ratings on each metric by design choice (access level, mutation, exploration, oracle). |
| `table_6_metrics_vs_year.py` | Table 6: ratings on each metric by publication year (2017–2026). |
| `table_8_llm_human_agreement.py` | Table 8: inter-expert agreement and LLM-expert agreement per metric. |
| `table_9_assessment_llm_vs_human.py` | Table 9: LLM preliminary and final expert assessment for each paper and metric. |
| `venue_counts.py` | Table 10: number of selected papers per venue. |
| `evaluator_agreements.py` | Evaluator agreement and arbitration statistics reported in Section 3.2. |
| `taxonomy_distribution.py` | Number of papers in each taxonomy category (the category sizes in the Table 5 header). |

Supporting analyses:

| Script | Output |
| --- | --- |
| `table_inter_expert_agreement.py` | Pairwise and three-way agreement between the experts per metric. |
| `table_assessment_experts_vs_consolidated.py` | Each expert's rating next to the final and LLM ratings, per paper and metric. |
| `expert_llm_agreement_analysis.py` | Lists every case where the final expert rating differs from the LLM rating, with both rationales (Appendix B). |
| `expert_agreement_analysis.py` | Lists disagreements between two or more assessment files given as arguments. |

Maintenance utilities, not needed to reproduce the tables: `extract_metric.py`, `remove_manual_entries.py`, `replace_llm_assessments.py`, `reset_llm_assessments.py`, and `require_current_metrics.py` (a completeness check imported by the table scripts).

## Running the LLM Pipeline

```bash
# 1) Create an environment (Python 3.10–3.12 recommended)
python -m venv .venv && source .venv/bin/activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) Set the API keys for the two evaluators and the arbitrator
export OPENAI_API_KEY=...
export GEMINI_API_KEY=...
export ANTHROPIC_API_KEY=...

# 4) Run the pipeline
python llm_assessment_pipeline.py -p papers -c codebook.json -o results/assessments.json
```

Options:

- `--paper <key or PDF path>` and `--metric "<metric name>"` restrict the run to one paper or one metric.
- `--override` re-assesses entries that already have an LLM assessment.
- `--no-cache` ignores the cached outputs in `llm_responses/` and queries the models again.

Notes:

- The pipeline only assesses PDFs whose file name matches a key in the output JSON. **It deletes any other PDF it finds in the paper directory**, so run it on a copy if the directory holds other files.
- Existing `manual` records are kept when the pipeline rewrites the output JSON.
- LLM outputs are not deterministic, so a fresh run can differ from the cached outputs in `llm_responses/`.

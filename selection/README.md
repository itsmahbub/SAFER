# Literature selection

## Database search

- **Database:** Google Scholar, IEEE, ACM, USENIX, NDSS, NeurIPS, ICLR, ICML
- **Keywords:**
  - **Title** contains one of: `fuzz`, `fuzzing`, `fuzzer`
  - **and** title or abstract contains one of: `deep learning`, `deep neural network`, `neural network`, `DNN`, `large language model`, `LLM`, `language model`, `jailbreak`, `jailbreaking`, `autonomous driving`, `speech recognition`, `image classification`


## Files

| File | Papers | Content |
|---|---|---|
| `round1_scholar.csv` | 88 | Round 1 Google Scholar collection (March 2026), with decision and reason (29 included) |
| `search_results.csv` | 712 | every search hit (title, year, venue) |
| `search_deduplicated.csv` | 688 | hits after merging duplicates and preprint/published versions, with citation counts |
| `search_screened.csv` | 163 | papers passing the significance criteria, with decision and reason (24 included) |
| `snowballed.csv` | 21 | papers found by backward/forward snowballing after Round 1 and not retrieved by the search (7 included) |

## Significance criteria

A paper passes if it is a conference paper in a CORE A*/A venue (main track), or a peer-reviewed paper averaging more than 10 citations per year since publication.
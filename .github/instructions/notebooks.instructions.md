---
applyTo: "notebooks/**"
---

# Notebooks Guidance
- Use notebooks for exploratory analysis or prompt experiments; move production logic into `src/` once stabilized.
- Keep each notebook focused on a single topic and under ~300 cells; split lengthy explorations into multiple files.
- Document objectives, required datasets, and environment setup in the first markdown cell.
- Store large outputs or datasets under `data/` instead of embedding them in the notebook.
- When findings result in code or documentation updates, link to the relevant PR or files and summarize in `CHANGE_LOG.md`.

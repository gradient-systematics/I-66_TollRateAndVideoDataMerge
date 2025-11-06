---
applyTo: "scripts/**"
---

# Scripts Guidance
- Use `scripts/` for automation helpers, CLI wrappers, and maintenance tasks—not core business logic.
- Keep entry-point scripts thin: validate inputs, call functions from `src/`, and handle logging or CLI parsing.
- Prefix scripts with verbs that describe their action (`run_collector.py`, `update_prompts.ps1`).
- Document required environments or credentials in file headers and reference supporting configs in `config/`.
- Before adding a new script, confirm an existing one cannot be extended; log significant additions in `CHANGE_LOG.md`.
- Store analysis outputs or samples under `data/` or `outputs/`, not inside `scripts/`.

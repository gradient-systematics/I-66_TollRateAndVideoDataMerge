---
applyTo: "config/**"
---

# Configuration Guidance
- Store non-secret configuration templates here (YAML, JSON, env examples). Keep secrets out of the repo; reference secure storage instead.
- Include a header or comment block explaining each setting and its default value.
- Provide sample files with `.example` suffix when appropriate (`settings.example.json`).
- Update `GENERAL_INSTRUCTIONS.md` when adding or renaming important config files so the folder map stays accurate.
- When configs change behavior, note it in `CHANGE_LOG.md` and remind collaborators to refresh their local setup.

---
applyTo: "**/*task*.ps1"
---

# Scheduled Task Script Guidance
- Keep scripts parameterized (for example `$TaskName`, `$ScriptPath`, `$Schedule`) so downstream teams can tailor them without editing logic.
- Retain the emphasis on omitting `-User` and `-RunLevel Highest`; this keeps tasks registered in the current user context without admin prompts.
- Preserve the round-time scheduling note (for example 07:00, 07:15, 07:30) and encourage maintainers to document why a specific cadence was chosen.
- When updating examples, mirror the existing setup/verification flow and avoid embedding project-specific secrets or absolute paths.
- If you sync changes back to the Markdown template, remember to log the update in `docs/templates/CHANGE_LOG.md` and flag it from `docs/templates/README.md` so consumers notice the revision.

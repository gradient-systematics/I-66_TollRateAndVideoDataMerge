# Change Log Template

Record meaningful updates to templates, instructions, and supporting assets. Keep entries chronological (newest first) so teams can trace how the documentation evolved.

## 2025-11-05 — Version v0.0.2
- **Summary**: Added a matched-video destination config and extended the matcher template to copy qualifying videos after toll alignment.
- **Affected Files**: `config/matched_video_output.txt`, `src/video_toll_matcher.py`, `docs/templates/GENERAL_INSTRUCTIONS.md`
- **Reason**: Ensure teams can automatically stage matched clips in a shared OneDrive location without manual intervention.
- **Validation**: Manual reasoning about filesystem operations and configuration parsing; no automated tests executed yet.
- **Next Steps**: Verify the configured OneDrive path exists on target machines and update local configs if directory structures differ.

## 2025-10-20 — Version v0.0.1
- **Summary**: Moved Markdown templates into `docs/templates/` and added a folder README to clarify usage.
- **Affected Files**: `docs/templates/*.md`, `docs/templates/README.md`, `README.md`, `scripts/github_bootstrap_repo.py`
- **Reason**: Centralize reusable templates in one directory for easier discovery and reuse.
- **Validation**: Manual review of updated paths and bootstrap script warnings.
- **Next Steps**: Update downstream projects to reference the new directory when copying templates.

## 2025-10-20 — Version v0.0.0
- **Summary**: Renamed the getting started materials to a User Manual template and aligned instructions.
- **Affected Files**: `USER_MANUAL.md`, `GETTING_STARTED.md`, `.github/instructions/user_manual.instructions.md`, `.github/instructions/getting_started.instructions.md`, `README.md`
- **Reason**: Provide clearer guidance for future operators who need a runbook-style reference.
- **Validation**: Manual review of updated templates.
- **Next Steps**: Encourage projects to migrate any existing `GETTING_STARTED.md` content into `USER_MANUAL.md` and remove the deprecated file when ready.

## YYYY-MM-DD — Version v0.0.0
- **Summary**: Brief description of what changed.
- **Affected Files**: `PROMPT_TEMPLATES.md`, `.github/copilot-instructions.md`
- **Reason**: Why the change was necessary.
- **Validation**: Notes on reviews, approvals, or tests run.
- **Next Steps**: Follow-up tasks or reminders.

## YYYY-MM-DD — Version v0.0.0
- ...

---
**Update Process**
1. Append a new dated section at the top whenever you change key templates or instructions.
2. Link to related pull requests, issues, or roadmap items.
3. Suggest the versioned git command before publishing (with explicit approval):
   ```powershell
   git status; git add .; git checkout -b v1.1.0; git commit -m "<message>"; git push -u origin v1.1.0
   ```
4. Notify stakeholders and ensure `.github/copilot-instructions.md` references stay accurate.

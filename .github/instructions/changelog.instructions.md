---
applyTo: "**/CHANGE_LOG.md"
---

# Change Log Editing Guidance
- Insert new entries at the top so the log stays reverse-chronological.
- Keep summaries concise (1–2 sentences) and link to supporting issues, PRs, or roadmap steps instead of restating details.
- Note which templates or instruction files changed and why, including any safety implications.
- If a version bump is warranted, suggest the PowerShell command `git status; git add .; git checkout -b vX.Y.Z; git commit -m "<message>"; git push -u origin vX.Y.Z`—but don't run it without explicit approval.
- Ensure `.github/copilot-instructions.md` remains aligned with the latest changes before finalizing the entry.

---
applyTo: "**/GIT_WORKFLOW.md"
---

# Git Workflow Editing Guidelines
- Present the workflow as a set of instructions, not a comprehensive cheat sheet.
- Maintain the standard layout:
	1. Overview of the workflow purpose and expectations
	2. Step-by-step stages (sync, branch, develop, review, release, cleanup) with brief explanations
	3. Representative command blocks only when they reinforce the instruction; keep them minimal and PowerShell-friendly
	4. Notes on approval requirements (force push, release command)
- Highlight commands that require explicit approval and reference `.github/copilot-instructions.md` for the versioned release flow.
- Update examples when branching conventions or tooling change; note adjustments in `CHANGE_LOG.md` and link to related docs (code review, deployment).

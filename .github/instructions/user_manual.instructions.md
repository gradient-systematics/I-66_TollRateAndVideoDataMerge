---
applyTo: "**/USER_MANUAL.md"
---

# User Manual Editing Guidelines
- Structure the guide as a numbered walkthrough from prerequisites to running the pipeline; keep each step short and actionable.
- Maintain this standard layout:
	1. Prerequisites (OS, tools, accounts)
	2. Environment setup (copy files, install deps, configure settings, verify)
	3. Working with input data (templates, validation script)
	4. Running the core workflow (commands, expected outputs)
	5. Customization tips (where to tweak code/config)
	6. Troubleshooting resources
	7. Next steps (onboarding checklist, roadmap)
- Replace placeholder commands (`TODO`) with real instructions before sharing; verify PowerShell compatibility on Windows.
- Reference canonical templates (input specs, scripts) via links rather than duplicating their content.
- Call out validation steps and troubleshooting resources so newcomers can confirm setup success.
- Whenever the setup process changes, update `CHANGE_LOG.md` and confirm `ONBOARDING_CHECKLIST.md` stays aligned.

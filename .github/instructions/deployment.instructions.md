---
applyTo: "**/DEPLOYMENT.md"
---

# Deployment Editing Guidelines
- Capture environment details (dev/staging/prod) in table form and keep branch/tag references current.
- Maintain the standard layout:
	1. Environment table (purpose, infrastructure, branch/tag, notes)
	2. Prerequisites (permissions, secrets, services)
	3. Deployment steps with example commands
	4. Validation checklist
	5. Rollback plan
	6. Scheduling/automation notes
	7. Post-deployment actions
- Provide runnable commands or links to automation scripts; mark placeholders that must be customized.
- Reference external runbooks or CI/CD pipelines instead of duplicating large procedures.
- Log deployment process changes in `CHANGE_LOG.md` and update `SAFETY_GUIDELINES.md` if risk posture shifts.

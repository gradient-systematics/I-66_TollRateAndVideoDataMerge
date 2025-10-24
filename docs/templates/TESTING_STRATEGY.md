# Testing Strategy Template

Use this outline to define testing expectations for agent-oriented projects. Customize the sections to match scope, automation level, and risk profile. Keep references to reusable scripts or checklists rather than duplicating detailed steps.

## Testing Objectives
- **Primary Goal**: `TODO` (e.g., "Validate Chrome-based scraper collects unique images")
- **Quality Bar**: `TODO` (response accuracy, uptime target, latency, etc.)
- **Risk Drivers**: `TODO` (data sensitivity, long-running jobs, external dependencies)

## Test Matrix
| Test Type | Scope | Owner | Frequency | Tooling / Commands | Pass Criteria | Notes |
|-----------|-------|-------|-----------|--------------------|---------------|-------|
| Unit | `TODO` | `TODO` | `On commit` | `pytest tests/unit` | `0 failures` | Cover helper utilities |
| Integration | `TODO` | `TODO` | `Daily` | `pytest tests/integration` | `All critical flows pass` | Requires staging creds |
| End-to-End | `TODO` | `TODO` | `Pre-release` | `scripts/run_e2e.ps1` | `Success < 5% retries` | Simulated prod |
| Prompt Regression | `TODO` | `TODO` | `Weekly` | `notebooks/prompt_regression.ipynb` | `No unexpected deltas` | Compare to baselines |

## Environments & Data
- **Local Dev**: `TODO` (setup commands, sample data)
- **Staging**: `TODO` (data refresh schedule, secrets management)
- **Production Monitoring**: `TODO` (metrics dashboards, alert thresholds)
- **Synthetic / Mock Data**: `TODO` (how to generate or refresh)

## Automation & Tooling
- List continuous integration jobs, test runners, and reporting tools.
- Note any manual approvals required before tests run (e.g., kickoff long-running scrapers).
- Document how to access logs, screenshots, or artifacts after test execution.

## Manual Verification Checklists
- Link to `docs/manual_testing.md` or equivalent.
- Include triggers for human-in-the-loop checks (new prompts, major refactors, high-risk releases).

## Failure Handling
- **Notification Channels**: `TODO`
- **Triage Process**: `TODO` (who investigates, turnaround expectations)
- **Bug Logging**: `TODO` (use `BUG_REPORT_TEMPLATE.md` or backlog tools)

## Maintenance & Review Cadence
- Reevaluate this strategy at each roadmap milestone or when new tooling is introduced.
- Log updates in `CHANGE_LOG.md` and sync with `.github/copilot-instructions.md` if testing guidance changes.
- Archive outdated test suites or scripts with notes to avoid confusion.

## Quick Start Checklist
1. Confirm environment activation and credentials.
2. Run smoke tests (`TODO` command) before deeper suites.
3. Execute prioritized test types based on recent changes.
4. Document results and risks; share next steps with stakeholders.

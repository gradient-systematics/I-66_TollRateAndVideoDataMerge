# General Instructions

Use these guidelines when adapting this template for a new project. They complement the Copilot instruction files and explain how humans should maintain the structure.

## Documentation Workflow
- Check whether an existing template already covers the need before creating new docs; update in place when possible.
- Link to canonical files (`ROADMAP.md`, `PROMPT_TEMPLATES.md`, etc.) instead of duplicating detail.
- Note significant documentation changes in `CHANGE_LOG.md` and ensure related instruction files remain consistent.
- Review this file (and `.github` instructions) at the start of each iteration to confirm they still describe the project accurately.

## Folder Structure
- Top-level directories are purpose-specific:
  - `src/` — production code modules and orchestrators.
  - `scripts/` — automation helpers and thin entry points.
  - `tests/` — unit/integration suites mirroring `src/`.
  - `docs/` — extended documentation, diagrams, manuals.
  - `config/` — non-secret configuration templates (use `.example` as needed).
  - `data/` — generated artifacts or sample datasets (keep large files gitignored).
  - `notebooks/` — exploratory analyses and experiments.
  - `archive/` — deprecated assets preserved for reference.
- Avoid adding files directly at the repo root unless they are cross-cutting guides.
- When introducing new folders, add a short `README.md` inside explaining purpose and update this section.

### File Placement Rules
- Source code lives under `src/`; scripts that invoke it belong in `scripts/`.
- Tests accompany their modules under `tests/` with mirrored structure.
- Documentation (planning notes, retrospectives, manuals) goes in `docs/`.
- Configuration samples or manifests belong in `config/` (never commit raw secrets).
- Maintain `config/matched_video_output.txt` with the absolute destination for toll-aligned video copies; keep the path current across environments.
- Data samples or generated artifacts should land in `data/` (or `outputs/` if created); commit only curated examples under `data/samples/` for reuse, and ensure they reflect the latest format while keeping bulk/generated files gitignored.
- Exploratory notebooks stay in `notebooks/`; move production-ready logic into `src/`.
- Deprecated or historical assets should move to `archive/` with context about their retirement.
- If a new category of asset appears, choose or create a directory that fits the above pattern, document it here, and update relevant instruction files.

## Coding Practices
- Keep files modular and under ~600–800 lines; split responsibilities when nearing the limit.
- Begin each code file with a header describing purpose, inputs, outputs, and key dependencies.
- Request approval before creating new code files and document the addition (including project structure updates).

## Environment & Tooling
- Confirm the active environment (virtualenv, Conda, etc.) before running commands or recommending changes.
- Prefer PowerShell-friendly commands on Windows; call out alternatives explicitly.
- Recommend but do not execute validation commands (lint/tests) without approval.

## Collaboration Norms
- Narrate multi-step work with short "done/next" updates; pause when plans change.
- Offer next-step suggestions after completing a task.
- Surface missing context instead of guessing, and outline options with trade-offs when multiple solutions exist.

## Safety & Compliance
- Reference `SAFETY_GUIDELINES.md` for riskier changes and flag any potential policy impacts.
- Avoid exposing secrets or credentials; point to secure storage instead.
- When significant work is ready, suggest (with approval) the PowerShell publishing command:
  ```powershell
  git status; git add .; git checkout -b v1.1.0; git commit -m "<message>"; git push -u origin v1.1.0
  ```

## Maintenance Checklist
1. Ensure folder structure matches the layout above; update docs if it changes.
2. Sync template updates across README and instruction files.
3. Verify environment and tooling guidance remains accurate.
4. Record updates in `CHANGE_LOG.md`.

## Refactor Workflow
1. Draft a plan summarizing goals, impacted modules, and expected benefits; confirm with stakeholders if scope is large.
2. Work in small, reviewable steps—prioritize reorganizing files before modifying logic.
3. Keep orchestrator files thin: move helper logic into dedicated modules under `src/`.
4. Update file headers, imports, and documentation (`ROADMAP.md`, `CHANGE_LOG.md`) to reflect the new structure.
5. Run or recommend applicable tests (unit, integration, lint) to validate no regressions.
6. Highlight risks, assumptions, and follow-up tasks in your summary when the refactor completes.

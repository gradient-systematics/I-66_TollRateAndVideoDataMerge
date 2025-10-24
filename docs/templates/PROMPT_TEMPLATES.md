# Prompt Templates Library

Use these reusable prompts when working with agent-oriented projects. Each entry includes placeholders to customize (`{like_this}`) and guardrails to keep outputs aligned with safety and documentation standards. Attach supporting files (using `#file:` references or Markdown links) when available instead of pasting large context.

## How to Use This Library
- Pick the template that matches your task category (planning, implementation, testing, etc.) and fill in the placeholders with project specifics.
- Before sending the prompt, confirm the active environment and gather relevant files so the agent can reference them efficiently.
- After the interaction, record any template tweaks or lessons in `CHANGE_LOG.md` so future teams benefit.

---

## 1. Planning & Scoping

### 1.1 Task Breakdown Prompt
**Purpose**: Turn a high-level feature or bug into actionable steps.
```
You are assisting with {project_name}. We need a step-by-step plan for:
{goal_statement}

Consider existing docs: {link_or_reference}
Constraints or risks: {risks}

Deliverables:
1. Ordered checklist of tasks (each task <= 2 sentences).
2. Call out open questions that require stakeholder input.
3. Note any files or templates we should create or update.
```
**Follow-up**: Confirm the plan with stakeholders and log accepted steps in the roadmap.

### 1.2 Decision Matrix Prompt
**Purpose**: Compare multiple implementation options.
```
We are deciding how to handle {decision_topic}.
Options: {option_list}
Evaluation criteria: {criteria}

Create a table with columns: Option, Benefits, Risks, Effort, Dependencies.
Highlight the recommended option and justify the choice in one paragraph.
```
**Follow-up**: Capture the matrix in `docs/options.md` or equivalent.

---

## 2. Implementation & Refactoring

### 2.1 Modular Implementation Prompt
**Purpose**: Implement a feature while enforcing small, focused files.
```
Task: Implement {feature} in {repo_area}.
Constraints:
- Keep files < 800 lines; create orchestrator modules when needed.
- Update file headers (purpose, inputs, outputs, key dependencies).
- Confirm environment {env_name} is active before running commands.

Steps to follow:
1. Outline the plan and wait for approval.
2. Implement changes, citing affected files.
3. Propose validation commands (tests, linters) without running them unless approved.
```
**Follow-up**: Suggest commit command when the change is review-ready.

### 2.2 Safe Refactor Prompt
**Purpose**: Restructure a large file while preserving behavior.
```
We need to refactor {file_path} (currently {line_count} lines) to improve modularity.
Goals:
- Extract logical units into new modules under {target_directory} (get approval before creating files).
- Maintain existing functionality; note any assumptions.
- Update documentation and headers accordingly.

Plan the refactor, then execute in stages with checkpoints for validation.
```
**Follow-up**: Link the refactor plan and results in the roadmap or change log.

---

## 3. Testing & Verification

### 3.1 Test Strategy Prompt
**Purpose**: Define or update testing approach for a feature.
```
Feature/Change: {feature}
Current tests: {existing_tests}
Constraints: {constraints}

Provide:
1. Recommended test types (unit, integration, scenario) with brief descriptions.
2. Specific files or suites to create/update.
3. Environment prerequisites and data mocks needed.
4. Risks if tests are skipped.
```
**Follow-up**: Add the plan to `TESTING_STRATEGY.md` and track completion.

### 3.2 Manual Run Checklist Prompt
**Purpose**: Prepare human-in-the-loop verification steps.
```
We need a manual verification checklist for {scenario}.
Context files: {links_or_files}

Create numbered steps covering setup, execution, validation, and rollback. Keep each step concise and note expected outcomes.
```
**Follow-up**: Store the checklist in `docs/manual_testing.md` or similar.

---

## 4. Documentation & Communication

### 4.1 Update Summary Prompt
**Purpose**: Summarize changes for stakeholders.
```
Summarize the latest work on {feature/area} for stakeholders.
Include:
- What changed (files, impacts).
- Validation performed.
- Risks or follow-up actions.
- Suggested next step.
```
**Follow-up**: Share in release notes or sprint update channels.

### 4.2 Retrospective Notes Prompt
**Purpose**: Capture learnings after a milestone.
```
We completed {milestone}. Gather retrospective notes covering:
1. What went well.
2. What was challenging.
3. Improvements for next time.
4. Decisions to revisit.
```
**Follow-up**: Save notes in `docs/retrospective.md` and feed action items into the roadmap.

---

## Adaptation Checklist
Before using any template:
- Replace placeholders with concrete details and confirm linked files exist.
- Remove sections that do not apply; add clarifying context if necessary.
- Note significant template edits in `CHANGE_LOG.md`.

## Versioning Reminder
After substantial template updates, suggest (with approval) the PowerShell command:
```powershell
git status; git add .; git checkout -b v1.1.0; git commit -m "<message>"; git push -u origin v1.1.0
```
Update the version and commit message appropriately.

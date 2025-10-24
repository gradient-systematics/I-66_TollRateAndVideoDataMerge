# Project Roadmap Template

This template captures the minimum structure for planning agent-oriented projects. Customize the phases, steps, and deliverables to match your scope, some of them might be too much and some of them might be not detailed enough, but keep the checklist format so progress stays traceable.

## Phase 1: Discovery & Alignment

### Step 1.1: Problem Framing
**Objective**: Clarify the problem statement, success metrics, and stakeholders.
**Deliverables**:
- [ ] Document project goals and in-scope outcomes in `docs/overview.md`.
- [ ] Capture key assumptions or open questions with owners.
- [ ] Record stakeholder contacts and decision cadence.
**Success Criteria**: Shared understanding of the problem and agreed-upon definition of done.

### Step 1.2: Option Review
**Objective**: Evaluate candidate approaches before committing to a build path.
**Deliverables**:
- [ ] Draft comparison matrix in `docs/options.md` covering benefits, risks, and tooling.
- [ ] Highlight fast experiments or proof points needed to choose a direction.
- [ ] Flag dependencies or constraints (data access, environments, approvals).
**Success Criteria**: Selected approach with rationale and documented trade-offs.

## Phase 2: Solution Design

### Step 2.1: Architecture Outline
**Objective**: Map system components, agent roles, and integration points.
**Deliverables**:
- [ ] Create or update `ARCHITECTURE.md` with diagrams or flow descriptions.
- [ ] List core modules and orchestrator files with expected responsibilities.
- [ ] Identify supporting docs (prompt templates, model configs, safety checks).
**Success Criteria**: Architecture approved by stakeholders and ready for implementation tasks.

### Step 2.2: Implementation Plan
**Objective**: Translate design into actionable work.
**Deliverables**:
- [ ] Break features into backlog items with owners and estimation notes.
- [ ] Define environment setup steps and validation checks.
- [ ] Schedule milestone reviews and testing gates.
**Success Criteria**: Plan signed off with clear entry/exit criteria for development.

## Phase 3: Delivery & Validation

### Step 3.1: Build & Integrate
**Objective**: Implement prioritized features and wire them together.
**Deliverables**:
- [ ] Track module completion using the checklist in `CHANGE_LOG.md` or sprint board.
- [ ] Verify new files follow header conventions and live in approved directories.
- [ ] Keep prompts, models, and scripts synced with their respective templates.
**Success Criteria**: Core functionality implemented and passes agreed validation.

### Step 3.2: Test & Launch Readiness
**Objective**: Validate solution quality and prepare release artifacts.
**Deliverables**:
- [ ] Execute test suite or manual checklist; log gaps and mitigations.
- [ ] Update documentation (`README.md`, `GENERAL_INSTRUCTIONS.md`, user guides) with latest flow.
- [ ] Collect release notes and recommend git push command for final approval.
**Success Criteria**: Solution meets acceptance criteria and has a repeatable deployment plan.

## Phase 4: Operate & Improve

### Step 4.1: Monitor & Iterate
**Objective**: Track outcomes post-launch and capture improvement opportunities.
**Deliverables**:
- [ ] Establish monitoring dashboards or logs aligned with success metrics.
- [ ] Gather feedback from users or stakeholders; document in `docs/retrospective.md`.
- [ ] Prioritize follow-up enhancements or risk mitigations.
**Success Criteria**: Ongoing performance meets targets and next steps are queued.

---
**Update Log**: When modifying this roadmap, note changes in `CHANGE_LOG.md` and adjust supporting docs accordingly.

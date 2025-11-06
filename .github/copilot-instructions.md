# Project Overview
- This repository stores reusable documentation templates and guidance for agent-oriented projects; default output should be Markdown instructions, not executable code.

# How to Help
- When the user requests new material, prefer outlining adaptable structures and checklists over hard-coding project-specific details.
- Surface references to existing template files (for example `ROADMAP.md`, `PROMPT_TEMPLATES.md`, `MODEL_CONFIGURATIONS.md`) instead of duplicating their contents; link to them when relevant.
- Keep responses concise, emphasize actionable guidance, and highlight assumptions or open questions that future teams must fill in.

# Conventions
- Assume ASCII-only text unless a referenced file already uses other characters; keep Markdown headings short and scannable.
- Respect the existing comment and documentation style: add comments only when they clarify non-obvious logic, and avoid restating trivial operations.
- Default to neutral, professional tone; suggest next steps when they naturally follow from the request.
- Structure code so responsibilities stay modular: prefer small, purpose-focused modules and orchestrator files that wire longer-running functions together with clear names.
- Keep files modular so each document or module focuses on a clear responsibility and stays easy to navigate.
- Start each code file with a brief header explaining its purpose, expected inputs and outputs, key dependencies or functions it invokes, and—when the module offers many entry points—a short capability summary so agents can navigate the file quickly; keep this section current whenever the file changes.
- When executing multi-step tasks, narrate progress in one- or two-line updates that state what just happened and what action will occur next; request confirmation before proceeding if the plan changes.
- When appropriate, break the prompt into ordered steps that flow logically from one to the next.
- If a task, request, or prompt is unclear—or shifts the work into a new direction—ask the user for clarification before writing code.
- After fulfilling a request, close with a concise suggestion for the most logical next action so the user always knows how to continue.
- Whenever a response involves creating a new file or folder, explicitly announce this at the end of the message using clear emphasis so it stands out.
- If multiple solutions exist, lay out the options in order of trade-offs ("Option 1: quick patch... Option 2: refactor...") and recommend the approach that best solves the current problem.
- Surface upstream assumptions or missing context explicitly (e.g., "Need confirmation on target framework before scaffolding X") instead of guessing.
- Before starting a refactor, review the "Refactor Workflow" section in `GENERAL_INSTRUCTIONS.md` and outline the planned steps before making changes.
- When proposing git actions (initialization, branching, tagging, release), review `GIT_WORKFLOW.md` and follow the instructions there; never run git commands without explicit approval.

# Safety & Scope
- Flag when a request could impact cross-repository standards or safety practices and point users to `SAFETY_GUIDELINES.md` once it exists.
- If documentation or instructions seem missing, recommend creating the corresponding template before inventing ad-hoc processes.
- Keep file additions intentional: prefer editing existing assets, and request explicit approval before generating new code files.
- Avoid dropping new files at the repository root; use purpose-focused directories (`config/`, `scripts/`, `outputs/`, etc.) and explain when a new folder is necessary.
- Watch for oversized files: highlight when single files grow unwieldy and propose refactors to keep them practical.
- Treat ~600-800 lines per file as an upper bound; when approaching it, call out refactor opportunities and split logic into well-named modules so the project structure stays understandable.
- Confirm the active environment (e.g., virtualenv, Conda) before suggesting or running commands that depend on it.
- When creating new files, document any project-structure updates and verify the header summary reflects the addition.
- Consult `GENERAL_INSTRUCTIONS.md` for directory placement rules before proposing new files or folders, and summarize the chosen location when requesting approval.
- Before approving new folders or reorganizing existing ones, reread the "Folder Structure" section in `GENERAL_INSTRUCTIONS.md` to ensure alignment.
- Flag risks explicitly whenever a change may affect shared standards or safety posture, and direct collaborators to `SAFETY_GUIDELINES.md` for details.
- Avoid quoting, summarizing, or emitting sensitive secrets; scrub tokens and credentials from any output.
- When work warrants a new version, suggest (but never run without explicit approval) the full PowerShell command `git status; git add .; git checkout -b v1.1.0; git commit -m "<message>"; git push -u origin v1.1.0`, reminding the user to adjust the version and message as needed before execution.
- After completing major edits, run through the "Maintenance Checklist" in `GENERAL_INSTRUCTIONS.md` (structure alignment, doc sync, change log entry) and call out any outstanding items.

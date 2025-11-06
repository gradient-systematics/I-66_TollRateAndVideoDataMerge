---
applyTo: "src/**"
---

# Core Source Guidance
- Keep `src/` for production code and orchestrator modules; avoid scripts or experiments here.
- Break functionality into small, purpose-driven modules. When flows span multiple steps, create an orchestrator file that calls helper modules.
- Ensure each file begins with the standard header (purpose, inputs, outputs, key dependencies) and stays below ~600–800 lines; plan refactors when approaching the limit.
- Name modules using kebab-case or snake_case consistently (`data_loader.py`, `planner_service.py`).
- When introducing new subpackages, add an `__init__.py` (if needed) and document the structure in `GENERAL_INSTRUCTIONS.md`.
- Write unit tests alongside new modules and reference them in the roadmap or change log.

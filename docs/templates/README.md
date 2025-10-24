# Templates Directory

This folder gathers the reusable Markdown templates that new projects can copy into their own repositories. Each file pairs with a guidance document in `.github/instructions/` (matched by filename) so agents and humans know how to maintain it.

## Using These Templates
- Refer to the matching instruction file before editing (for example `docs/templates/ROADMAP.md` pairs with `.github/instructions/roadmap.instructions.md`).
- Customize placeholders only after copying into the target project; keep this library generic so it stays reusable.
- When templates change, log the update in `docs/templates/CHANGE_LOG.md` and confirm related instruction files stay in sync.

## Updating the Library
1. Add or revise the Markdown template under `docs/templates/`.
2. Update or create the companion file in `.github/instructions/` if the guidance needs to evolve.
3. Record the change in `docs/templates/CHANGE_LOG.md` and mention any follow-up work required.
4. Notify teams consuming the templates so they can pull in the latest updates.

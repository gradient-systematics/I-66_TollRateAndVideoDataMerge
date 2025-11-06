---
applyTo: "tests/**"
---

# Testing Guidance
- Mirror the `src/` structure so each module has corresponding tests.
- Use descriptive file names (`test_camera_collector.py`) and group scenario tests logically.
- Keep test files focused and under ~500 lines; split fixtures/utilities into helper modules when needed.
- Document test setup requirements (data fixtures, environment variables) in the file header.
- Prefer deterministic tests; flag non-deterministic behavior in comments and suggest mitigations.
- Update `TESTING_STRATEGY.md` whenever new suites or frameworks are introduced.

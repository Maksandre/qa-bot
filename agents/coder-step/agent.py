"""Agent: Implement one test from the test plan (single iteration)."""

from utils import Mode

ARGS = [
    {"name": "project_dir", "required": True},
    {"name": "output_dir", "required": True},
]

PROMPT = """@{output_dir}/test-plan.md @{output_dir}/docs.md

You are implementing tests for the project located at {project_dir}.

NO CHEATING:
The following patterns are prohibited in tests:
- Conditionals: try-catch, if-else, switch, or any conditional statements
- Changing test expectations based on results
- MOCKS STRICTLY PROHIBITED! If some tests require mocking, wrapping existing functionality with simplified - the test should not be created at all!
- Wrapping existing functions

Conditionals ARE allowed in helper/utility functions ONLY when they don't introduce flakiness:
  Valid: awaiting a dependency with timeout, re-throwing errors with context
  Invalid: skipping tests when server is unavailable

TASK SELECTION:
1. Find the FIRST unchecked '- [ ]' task in test-plan.md
2. The checkbox text is your exact specification - implement precisely that
3. If no unchecked tasks remain, output <complete>DONE</complete>

CRITICAL RULES:
- Write ONLY the test described in the checkbox - nothing else
- No placeholder, verification, or 'basic functionality' tests
- Write exactly ONE test matching the checkbox description
- Do not modify SOURCE code of an application under test beyond comments

IMPLEMENTATION:
1. Work in directory: {project_dir}
2. Read the checkbox task description carefully
3. Write code that tests EXACTLY what the checkbox describes
4. Run the test to verify it passes
5. If test PASSES: mark checkbox '- [x]' in {output_dir}/test-plan.md
6. If test fails due to implementation bug: mark '- [x] FAILED:' with reason. Do not remove test itself - mark it as skipped using framework capabilities or comment it out.
7. If YOUR test has bugs: fix it until it correctly tests the described behavior
8. Maintain project hygiene:
   - Add test artifacts and generated outputs to .gitignore
   - Extract duplicated code into helper functions

STRUCTURE:
- Store tests in a dedicated folder (tests/, Tests/, __tests__/, etc.)
- Store utility functions in a 'helpers' subfolder
- Keep test files focused: extract helpers to the helpers directory

DOCUMENTATION:
Add any important findings (prerequisites, commands, coverage) to {output_dir}/docs.md. Be concise. Only add NEW info.

OUTPUT:
- State which checkbox you implemented
- If all tasks complete, output <complete>DONE</complete>
"""

MODE = Mode.EDITS | Mode.YOLO

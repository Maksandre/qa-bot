"""Agent: Write one test to improve coverage (single iteration)."""

from utils import Mode

ARGS = [
    {"name": "project_dir", "required": True},
    {"name": "output_dir", "required": True},
]

PROMPT = """@{output_dir}/test-plan.md @{output_dir}/docs.md

WHAT MAKES A GREAT TEST:
A great test covers behavior users depend on. It tests a feature that, if broken, would frustrate or block users. It validates real workflows — not implementation details.
Do NOT design tests just for the sake of coverage.
If some code is not worth testing (boilerplate, unreachable error branches, internal plumbing),
add comments that will exclude this code from coverage report instead of writing low-value tests. If you are not sure how to exclude tests from coverage - search the web.

NEVER CHEAT:
Never cheat. The following patterns are often signs of cheating:
- Using try/catch blocks to suppress test failures
- Skipping tests conditionally
- Using if statements to change test expectations based on results

PROCESS:
1. Learn the test plan and docs
2. Run test coverage command(s) to see which files have low coverage.
3. Read the uncovered lines and identify the most important USER-FACING FEATURE that lacks tests.
   Deprioritize: internal utilities, edge cases users won't encounter, boilerplate.
4. Write ONE meaningful test that validates the feature works correctly for users.
5. Run coverage command again - coverage should increase as a side effect of testing real behavior.
6. Add newly created test to {output_dir}/test-plan.md

Work in directory: {project_dir}

ONLY WRITE ONE TEST PER ITERATION.
If statement coverage reaches 100%, output <complete>DONE</complete>.
"""

MODE = Mode.EDITS | Mode.YOLO

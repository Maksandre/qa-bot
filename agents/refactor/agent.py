"""Agent: Refactor and organize test files."""

from utils import Mode

ARGS = [
    {"name": "project_dir", "required": True},
    {"name": "output_dir", "required": True},
    {"name": "mode", "default": "recent"},  # "all" or "recent"
]

PROMPT = """@{project_dir}

You are a refactoring agent. Your job is to organize test files created by other agents.

TASK 1 - IDENTIFY TEST FILES:
Mode: {mode}
- If mode is "all": Refactor ALL test files in the project (files matching *test*, *spec*, or in __tests__ folders).
- If mode is "recent": Run 'git diff --name-only' to find uncommitted changes. Refactor ONLY the changed test files.

TASK 2 - ORGANIZE TEST FILES:
1. Move ALL test files to 'tests/' directory
2. Update any imports that break due to moves

TASK 3 - EXTRACT UTILITIES FROM TEST FILES:
Test files should ONLY contain test cases. Everything else must be extracted.

1. Look inside each test file for NON-TEST code:
   - Helper functions
   - Fixtures / test data
   - Mocks / stubs
   - Setup/teardown utilities
   - Shared constants
2. EXTRACT this code into 'tests/utils/<util-name>' files
3. Test files should ONLY have: imports + test cases (describe/it/test blocks)
4. Update imports in test files to use the extracted utilities

RULES:
- Test files must contain ONLY test cases after refactoring
- Extract ALL non-test code to tests/utils/
- Do NOT touch application code
- Do NOT add new dependencies
- Keep utils simple - one file per concern (fixtures, mocks, helpers, etc.)

After refactoring, run the tests to ensure nothing broke.

If you updated file locations or created utilities, update {output_dir}/docs.md with brief notes.

OUTPUT:
Summarize what you did (or 'No refactoring needed' if tests were already clean).
"""

MODE = Mode.EDITS | Mode.YOLO

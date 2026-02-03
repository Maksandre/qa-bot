"""Agent: Design test cases for one testing approach (single iteration)."""

from utils import Mode

ARGS = [
    {"name": "project_dir", "required": True},
    {"name": "output_dir", "required": True},
]

PROMPT = """@{project_dir} @{output_dir}/test-plan.md @{output_dir}/docs.md

<credo>
## CREDO

Great tests:
- Cover behavior users depend on
- Test features that would block users if broken
- Validate real workflows, not implementation details
</credo>

<coverage>
Do NOT design tests just for the sake of coverage. If some code is not worth testing (boilerplate, unreachable error branches, internal plumbing),
add comments that will exclude this code from coverage report instead of writing low-value tests.

If you are not sure how to exclude code from coverage, search the web.
</coverage>

<task>
For the test plan, find the FIRST testing approach under '### Approach' that is INCOMPLETE.

An approach is INCOMPLETE if it does NOT have ALL of these subsections:
- '#### Tech stack' subsection with description
- '#### Test cases' subsection with checklist items

For ONLY THIS incomplete approach, UPDATE the test plan:

#### Tech stack
<description of libraries/tools and commands to run tests, coverage, and infrastructure>

#### Test cases
- [ ] <test scenario 1>
- [ ] <test scenario 2>
...

1. TECH STACK:
  - Check the project's dependencies
  - If the project already uses testing tools, prefer those
  - If you cannot determine the appropriate libraries from the codebase, search the web
  - Describe what libraries/tools to use for this testing approach
  - Include the commands to: run tests, check coverage, spin up test infrastructure (if needed)
  - MOCKS / STUBS STRICTLY PROHIBITED! If some test types require mocking or wrapping existing functionality with simplified substitutes, the test should not be designed!

2. VALIDATE ENVIRONMENT (CRITICAL):
  Actually RUN commands to verify the tech stack works:
    - Can the runtime execute? (run version commands)
    - Are dependencies installed? (check lock files, run install if needed)
    - Are required environment variables set? (API keys, config paths)
    - Can servers/databases/services start? Actually try to start them
    - Are required ports available?

  If environment requires creating any temporary files, symlinks, docker files
    - Prefer to store them in {project_dir}/tests/helpers directory.
    - Otherwise consider adding these files to gitignore.
    - Consider providing bash scripts to configure the environment.

  If validation FAILS:
    - Add '**BLOCKED**: <reason>' right after the '#### Tech stack' heading
    - DO NOT create test cases for blocked sections
    - Document the blocker in {output_dir}/docs.md under '## Environment Issues'
    - Move to output step

  If validation PASSES:
    - Document working setup in {output_dir}/docs.md under '## Environment Setup'
    - Continue to step 3


3. CRITICAL TEST CASES (only if not blocked):
   - Analyze the project source code to identify user-facing features relevant to this testing approach
   - Focus on behavior users depend on — what would frustrate or block users if broken?
   - For integration-level tests, design scenario-based tests
   - Think carefully about edge cases that could cause real problems
   - Think carefully about negative tests
   - Before writing a test, ask yourself if this test is really meaningful. Never add low-value tests
   - Create a checklist with ONE checkbox per test scenario. Format: - [ ] Test <specific scenario description>

4. UPDATE THE TEST PLAN:
  Add the following structure under the incomplete approach in the test plan:

  #### Tech stack
  <description of libraries/tools and commands to run tests, coverage, and infrastructure>

  #### Test cases
  - [ ] <test scenario 1>
  - [ ] <test scenario 2>
  ...

IMPORTANT:
- Process only ONE approach per iteration
- Do not modify approaches that already have Tech stack AND Critical test cases subsections
- Be specific in test scenarios — avoid vague descriptions
</task>

<output>
After updating the test plan, output a brief summary of what approach you processed and how many test cases you added.

If ALL approaches in the test plan already have Tech stack AND Critical test cases subsections, output:
<complete>DONE</complete>
</output>
"""

MODE = Mode.EDITS | Mode.YOLO

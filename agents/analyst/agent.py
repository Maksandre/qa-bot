"""Agent: Analyze project and create test plan."""

from utils import Mode

ARGS = [
    {"name": "project_dir", "required": True},
    {"name": "output_dir", "required": True},
]

PROMPT = """@{project_dir}

<credo>
## CREDO

Great tests:
- Cover behavior users depend on
- Test features that would block users if broken
- Validate real workflows, not implementation details
</credo>

<task>
Analyze the project by reviewing:
- Documentation (README, markdown files)
- Source code and comments
- Git history

Create a document with two sections:

1. ABOUT
   - Main purpose
   - User workflows
   If unclear from the sources, keep it generic.

2. TEST PLAN
   - What to test and what to skip
   - Key risks
   - Test types based on risks and Credo
   - FOCUS ON: approach, test types, infrastructure
   - Each test type must directly address a key risk:
      - Prioritize tests covering real user behavior. Do not overkill; if some test types overlap significantly enough, pick the most valuable.
      - Aim for 90%+ coverage but remember it is not the ultimate goal — real use cases ARE.
      - MOCKS / STUBS STRICTLY PROHIBITED! If some test types require mocking or wrapping existing functionality with simplified versions, the test should not be designed!

   - NEVER INCLUDE: specific test cases, files, functions, or implementation details.
</task>

<example>
## About

**Purpose**: REST API service for math calculations. ...

**Usage**: Users obtain an API key from the website and call API methods. ...

## Test Plan

### In Scope

- ...

### Out of Scope

- Internal utilities
- Dev scripts

### Key Risks

- ...

## Testing Strategy

### Unit Tests

...

### API Tests

Run Postgres in Docker, server locally. ...

</example>

<output>
Save to {output_dir}/test-plan.md. Maximum two pages.
</output>
"""

MODE = Mode.EDITS | Mode.YOLO

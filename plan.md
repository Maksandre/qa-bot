# Workflows: Orchestrating Agents and Scripts

## Overview
Add a new **workflow** concept that orchestrates existing agents and shell scripts. Agents remain unchanged as simple single-prompt units.

```
agents/          # Single-prompt Claude agents (unchanged)
  weather/
    agent.py     # PROMPT, MODE, ARGS

workflows/       # NEW: Orchestration layer
  deploy/
    workflow.py  # Runs agents + scripts in sequence/loops
    scripts/
      build.sh
```

## Core Concept

| Concept | Purpose |
|---------|---------|
| **Agent** | Single Claude prompt (existing, unchanged) |
| **Workflow** | Orchestrates agents + scripts with loops, conditions, parallel |

## Workflow Definition (Python DSL)

```python
# workflows/deploy/workflow.py
from utils.workflow import Workflow, RunAgent, RunScript, Loop, Parallel, Condition

workflow = Workflow(
    name="deploy",
    args=[{"name": "env", "default": "staging"}],
    steps=[
        RunScript(name="build", script="scripts/build.sh", args=["{env}"]),
        RunAgent(name="test", agent="run-tests", output_var="test_result"),
        Condition(
            check=lambda ctx: "PASSED" in ctx.get("test_result", ""),
            if_true=[
                RunAgent(name="deploy", agent="deploy-to-server", args={"env": "{env}"}),
            ],
        ),
    ],
)
```

## Workflow Primitives

```python
@dataclass
class RunAgent:
    """Run an existing agent from agents/ directory."""
    name: str               # Step name
    agent: str              # Agent name (looks up agents/<agent>/agent.py)
    args: dict[str, str] = {}  # Arguments to pass to agent
    output_var: str | None = None  # Capture agent output

@dataclass
class RunScript:
    """Run a shell script directly (no Claude)."""
    name: str
    script: str             # Path relative to workflow dir
    args: list[str] = []
    output_var: str | None = None

@dataclass
class Loop:
    """Repeat steps N times or until condition."""
    name: str
    steps: list[StepUnion]
    max_iterations: int = 10
    until: Callable[[dict], bool] | None = None
    while_: Callable[[dict], bool] | None = None

@dataclass
class Parallel:
    """Execute steps concurrently."""
    name: str
    steps: list[StepUnion]

@dataclass
class Condition:
    """Branch based on context."""
    check: Callable[[dict], bool]
    if_true: list[StepUnion]
    if_false: list[StepUnion] = []

@dataclass
class Workflow:
    name: str
    steps: list[StepUnion]
    args: list[dict] = []  # CLI args schema (same format as agents)
```

## Files to Create

### 1. `utils/workflow.py`
All workflow primitives (dataclasses above).

### 2. `utils/context.py`
```python
@dataclass
class WorkflowContext:
    args: dict[str, str]       # CLI arguments
    outputs: dict[str, str]    # Step outputs (keyed by output_var)
    workflow_dir: Path         # For resolving script paths
    cwd: Path

    def get(self, key: str, default=None) -> str
    def set(self, key: str, value: str) -> None
    def format_string(self, template: str) -> str

    # File operations for shared file communication
    def read_file(self, path: str) -> str
        """Read file content (resolves relative to cwd)."""
    def file_exists(self, path: str) -> bool
    def file_contains(self, path: str, pattern: str) -> bool
        """Check if file contains pattern (regex supported)."""
```

### 3. `utils/executor.py`
```python
class WorkflowExecutor:
    def execute(self) -> Generator[StepResult, None, bool]
    def _execute_agent(self, step: RunAgent) -> StepResult
        # Calls load_agent() and run_claude_with_output()
    def _execute_script(self, step: RunScript) -> StepResult
        # Runs subprocess directly
    def _execute_loop(self, step: Loop)
    def _execute_parallel(self, step: Parallel)
    def _execute_condition(self, step: Condition)
```

## Files to Modify

### `utils/claude.py`
Add function to capture output:
```python
def run_claude_with_output(prompt, mode, cwd, allowlist, show_tools) -> tuple[str, int]:
    """Run Claude and return (captured_output, exit_code)."""
```

### `run.py`
Add workflow commands and loader:
```python
WORKFLOWS_DIR = AFK_DIR / "workflows"

def get_workflows() -> list[str]
def load_workflow(name: str) -> Workflow

@cli.command("workflow")
def run_workflow(workflow: str, args: tuple[str, ...], tools: bool):
    """Run a workflow."""

@cli.command("workflow-dry-run")
def dry_run_workflow(workflow: str, args: tuple[str, ...]):
    """Show workflow steps without running."""

@cli.command("list-workflows")
def list_workflows():
    """List available workflows."""
```

### `utils/__init__.py`
Export: `Workflow`, `RunAgent`, `RunScript`, `Loop`, `Parallel`, `Condition`

## CLI Commands

```bash
# Existing agent commands (unchanged)
afk list                    # List agents
afk run weather             # Run agent
afk dry-run weather         # Preview agent

# New workflow commands
afk list-workflows          # List workflows
afk workflow deploy -e prod # Run workflow
afk workflow-dry-run deploy # Preview workflow steps
```

## Directory Structure After Implementation

```
afk/
├── run.py                    # Add workflow commands
├── utils/
│   ├── __init__.py          # Export workflow primitives
│   ├── claude.py            # Add run_claude_with_output()
│   ├── workflow.py          # NEW: Workflow primitives
│   ├── context.py           # NEW: WorkflowContext
│   └── executor.py          # NEW: WorkflowExecutor
├── agents/                   # UNCHANGED
│   ├── weather/agent.py
│   ├── greet/agent.py
│   └── ls/agent.py
└── workflows/                # NEW
    └── example/
        ├── workflow.py
        └── scripts/
            └── build.sh
```

## Implementation Order

1. **Create `utils/workflow.py`** - Primitives: RunAgent, RunScript, Loop, Parallel, Condition, Workflow
2. **Create `utils/context.py`** - WorkflowContext class
3. **Modify `utils/claude.py`** - Add `run_claude_with_output()` function
4. **Create `utils/executor.py`** - WorkflowExecutor
5. **Modify `run.py`** - Add workflow commands: list-workflows, workflow, workflow-dry-run
6. **Update `utils/__init__.py`** - Export new primitives
7. **Create `workflows/` directory** with example workflow

## Example Workflows

### Loop: Retry tests until pass
```python
workflow = Workflow(
    name="retry-tests",
    steps=[
        Loop(
            name="test_loop",
            max_iterations=5,
            until=lambda ctx: "PASSED" in ctx.get("result", ""),
            steps=[
                RunAgent(name="test", agent="run-tests", output_var="result"),
                RunAgent(name="fix", agent="fix-code"),
            ],
        ),
    ],
)
```

### Parallel: Run checks simultaneously
```python
workflow = Workflow(
    name="checks",
    steps=[
        Parallel(
            name="all_checks",
            steps=[
                RunAgent(name="lint", agent="linter", output_var="lint"),
                RunAgent(name="test", agent="tests", output_var="test"),
                RunScript(name="security", script="scripts/scan.sh", output_var="sec"),
            ],
        ),
        RunAgent(name="report", agent="summarize", args={"data": "{lint}\n{test}\n{sec}"}),
    ],
)
```

### Sequential with scripts
```python
workflow = Workflow(
    name="deploy",
    args=[{"name": "env", "flag": "-e", "default": "staging"}],
    steps=[
        RunScript(name="build", script="scripts/build.sh", args=["{env}"]),
        RunAgent(name="test", agent="run-tests"),
        RunScript(name="deploy", script="scripts/deploy.sh", args=["{env}"]),
    ],
)
```

### File-based communication: Checklist pattern
```python
# workflows/checklist-tasks/workflow.py
#
# Pattern: Agent A creates checklist file, Agent B processes items in loop,
# script validates completion

workflow = Workflow(
    name="checklist-tasks",
    args=[{"name": "task", "required": True}],
    steps=[
        # Step 1: Generate checklist file
        RunAgent(
            name="create_checklist",
            agent="checklist-agent",
            args={"task": "{task}", "output": "task.md"},
        ),

        # Step 2: Loop until all items checked
        Loop(
            name="process_items",
            max_iterations=20,
            # Stop when validation script returns success (exit 0)
            until=lambda ctx: ctx.get("validation_result") == "complete",
            steps=[
                # Agent reads task.md, does work, marks item as done
                RunAgent(
                    name="do_work",
                    agent="task-worker",
                    args={"checklist": "task.md"},
                ),
                # Script checks for unmarked items: [ ]
                # Returns "complete" if none found, "incomplete" otherwise
                RunScript(
                    name="validate",
                    script="scripts/check_complete.sh",
                    args=["task.md"],
                    output_var="validation_result",
                ),
            ],
        ),
    ],
)
```

**scripts/check_complete.sh:**
```bash
#!/bin/bash
# Check if any unchecked items remain in markdown checklist
if grep -q '^\s*- \[ \]' "$1"; then
    echo "incomplete"
else
    echo "complete"
fi
```

**How it works:**
1. `checklist-agent` creates `task.md` with items like `- [ ] Item 1`
2. Loop runs `task-worker` which reads task.md, does work, marks items `- [x] Done`
3. `check_complete.sh` validates - returns "complete" when no `[ ]` remain
4. Loop terminates when `validation_result == "complete"`

**Alternative: Check file content directly in condition:**
```python
Loop(
    name="process_items",
    max_iterations=20,
    # Use ctx.file_contains() to check file directly
    until=lambda ctx: not ctx.file_contains("task.md", r"^\s*- \[ \]"),
    steps=[...],
)
```

## Verification

1. Existing agents work unchanged: `afk run weather`
2. `afk list-workflows` shows workflows from workflows/ dir
3. `afk workflow-dry-run <name>` shows all steps with args
4. `afk workflow <name>` executes steps in order
5. Loop terminates on condition or max iterations
6. Parallel steps run concurrently
7. Output variables pass between steps: `{var}` substitution
8. File-based communication: agents can share data via files
9. `ctx.read_file()` and `ctx.file_contains()` work in conditions

"""Workflow primitives for orchestrating agents and scripts."""

from dataclasses import dataclass, field
from typing import Callable, Union

# Forward declaration for type hints
StepUnion = Union["RunAgent", "RunScript", "Loop", "Parallel", "Condition"]


@dataclass
class RunAgent:
    """Run an existing agent from agents/ directory."""

    name: str  # Step name
    agent: str  # Agent name (looks up agents/<agent>/agent.py)
    args: dict[str, str] = field(default_factory=dict)  # Arguments to pass to agent
    output_var: str | None = None  # Capture agent output


@dataclass
class RunScript:
    """Run a shell script directly (no Claude)."""

    name: str
    script: str  # Path relative to workflow dir
    args: list[str] = field(default_factory=list)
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
    if_false: list[StepUnion] = field(default_factory=list)


@dataclass
class Workflow:
    """Workflow definition that orchestrates agents and scripts."""

    name: str
    steps: list[StepUnion]
    args: list[dict] = field(default_factory=list)  # CLI args schema (same format as agents)

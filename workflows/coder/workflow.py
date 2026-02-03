"""Workflow: Implement tests from the test plan."""

from utils import Loop, RunAgent, Workflow

workflow = Workflow(
    name="coder",
    args=[
        {"name": "project_dir", "required": True},
        {"name": "output_dir", "required": True},
        {"name": "max_iterations", "flag": "-n", "default": "50"},
    ],
    steps=[
        Loop(
            name="coder-loop",
            max_iterations=50,  # Will be overridden by parsed args
            until=lambda ctx: "<complete>DONE</complete>" in ctx.get("last_output", ""),
            steps=[
                RunAgent(
                    name="coder-step",
                    agent="coder-step",
                    args={
                        "project_dir": "{project_dir}",
                        "output_dir": "{output_dir}",
                    },
                    output_var="last_output",
                ),
            ],
        ),
    ],
)

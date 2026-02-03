"""Workflow: Improve test coverage iteratively."""

from utils import Loop, RunAgent, Workflow

workflow = Workflow(
    name="coverage",
    args=[
        {"name": "project_dir", "required": True},
        {"name": "output_dir", "required": True},
        {"name": "max_iterations", "flag": "-n", "default": "20"},
    ],
    steps=[
        Loop(
            name="coverage-loop",
            max_iterations=20,  # Will be overridden by parsed args
            until=lambda ctx: "<complete>DONE</complete>" in ctx.get("last_output", ""),
            steps=[
                RunAgent(
                    name="coverage-step",
                    agent="coverage-step",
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

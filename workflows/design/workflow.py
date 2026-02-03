"""Workflow: Design test cases for all testing approaches."""

from utils import Loop, RunAgent, Workflow

workflow = Workflow(
    name="design",
    args=[
        {"name": "project_dir", "required": True},
        {"name": "output_dir", "required": True},
        {"name": "max_iterations", "flag": "-n", "default": "10"},
    ],
    steps=[
        Loop(
            name="design-loop",
            max_iterations=10,  # Will be overridden by parsed args
            until=lambda ctx: "<complete>DONE</complete>" in ctx.get("last_output", ""),
            steps=[
                RunAgent(
                    name="design-step",
                    agent="design-step",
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

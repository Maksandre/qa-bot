"""Workflow executor for running workflows."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Generator

from .context import WorkflowContext
from .workflow import Condition, Loop, Parallel, RunAgent, RunScript, StepUnion, Workflow


@dataclass
class StepResult:
    """Result from executing a workflow step."""

    name: str
    success: bool
    output: str = ""
    exit_code: int = 0


class WorkflowExecutor:
    """Executes workflow steps."""

    def __init__(
        self,
        workflow: Workflow,
        context: WorkflowContext,
        *,
        load_agent_func,
        run_claude_func,
        show_tools: bool = False,
    ):
        """Initialize executor.

        Args:
            workflow: The workflow to execute.
            context: The workflow context with args and outputs.
            load_agent_func: Function to load agent (name) -> (prompt, mode, args_schema, scripts).
            run_claude_func: Function to run claude with output capture.
            show_tools: Whether to show tool calls.
        """
        self.workflow = workflow
        self.context = context
        self.load_agent = load_agent_func
        self.run_claude = run_claude_func
        self.show_tools = show_tools

    def execute(self) -> Generator[StepResult, None, bool]:
        """Execute the workflow steps, yielding results.

        Returns:
            Generator yielding StepResult for each step, final return is overall success.
        """
        success = True
        for step in self.workflow.steps:
            for result in self._execute_step(step):
                yield result
                if not result.success:
                    success = False
        return success

    def _execute_step(self, step: StepUnion) -> Generator[StepResult, None, None]:
        """Execute a single step based on its type."""
        if isinstance(step, RunAgent):
            yield self._execute_agent(step)
        elif isinstance(step, RunScript):
            yield self._execute_script(step)
        elif isinstance(step, Loop):
            yield from self._execute_loop(step)
        elif isinstance(step, Parallel):
            yield from self._execute_parallel(step)
        elif isinstance(step, Condition):
            yield from self._execute_condition(step)

    def _execute_agent(self, step: RunAgent) -> StepResult:
        """Execute an agent step."""
        from .claude import Mode

        try:
            prompt, mode, args_schema, scripts = self.load_agent(step.agent)

            # Format args with context values
            formatted_args = self.context.format_args(step.args)

            # Apply args to prompt
            if formatted_args:
                prompt = prompt.format(**formatted_args)

            # Add script paths to prompt
            if scripts:
                script_list = "\n".join(str(s) for s in scripts)
                prompt = f"{prompt}\n\nAvailable scripts:\n{script_list}"

            # Build allowlist
            allowlist = []
            if Mode.EDITS in mode:
                allowlist.extend(["Edit", "Write"])
            if Mode.WEB_SEARCH in mode:
                allowlist.append("WebSearch")
            for script in scripts:
                allowlist.append(f"Bash({script}:*)")

            # Run Claude
            output, exit_code = self.run_claude(
                prompt,
                mode=mode,
                cwd=self.context.cwd,
                allowlist=allowlist,
                show_tools=self.show_tools,
            )

            # Store output if requested
            if step.output_var:
                self.context.set(step.output_var, output.strip())

            return StepResult(
                name=step.name,
                success=exit_code == 0,
                output=output,
                exit_code=exit_code,
            )
        except Exception as e:
            return StepResult(
                name=step.name,
                success=False,
                output=str(e),
                exit_code=1,
            )

    def _execute_script(self, step: RunScript) -> StepResult:
        """Execute a script step."""
        try:
            # Resolve script path relative to workflow directory
            script_path = self.context.workflow_dir / step.script
            if not script_path.exists():
                return StepResult(
                    name=step.name,
                    success=False,
                    output=f"Script not found: {script_path}",
                    exit_code=1,
                )

            # Format args with context values
            formatted_args = self.context.format_list(step.args)

            # Run the script
            result = subprocess.run(
                [str(script_path)] + formatted_args,
                cwd=self.context.cwd,
                capture_output=True,
                text=True,
            )

            output = result.stdout + result.stderr
            print(output, end="", flush=True)

            # Store output if requested
            if step.output_var:
                self.context.set(step.output_var, result.stdout.strip())

            return StepResult(
                name=step.name,
                success=result.returncode == 0,
                output=output,
                exit_code=result.returncode,
            )
        except Exception as e:
            return StepResult(
                name=step.name,
                success=False,
                output=str(e),
                exit_code=1,
            )

    def _execute_loop(self, step: Loop) -> Generator[StepResult, None, None]:
        """Execute a loop step."""
        iteration = 0

        while iteration < step.max_iterations:
            # Check while_ condition at start
            if step.while_ is not None and not step.while_(self.context):
                break

            # Check until condition at start (stop if true)
            if step.until is not None and step.until(self.context):
                break

            print(f"\n--- Loop '{step.name}' iteration {iteration + 1} ---", file=sys.stderr)

            # Execute all steps in the loop
            for substep in step.steps:
                for result in self._execute_step(substep):
                    yield result
                    if not result.success:
                        # Continue loop even on failure (let until/while decide)
                        pass

            iteration += 1

        yield StepResult(
            name=step.name,
            success=True,
            output=f"Completed {iteration} iterations",
            exit_code=0,
        )

    def _execute_parallel(self, step: Parallel) -> Generator[StepResult, None, None]:
        """Execute steps in parallel."""
        results = []

        with ThreadPoolExecutor() as executor:
            # Submit all non-nested steps (RunAgent, RunScript)
            futures = {}
            for substep in step.steps:
                if isinstance(substep, (RunAgent, RunScript)):
                    if isinstance(substep, RunAgent):
                        future = executor.submit(self._execute_agent, substep)
                    else:
                        future = executor.submit(self._execute_script, substep)
                    futures[future] = substep
                else:
                    # For nested control flow, execute sequentially
                    for result in self._execute_step(substep):
                        results.append(result)

            # Collect parallel results
            for future in as_completed(futures):
                result = future.result()
                results.append(result)

        # Yield all results
        for result in results:
            yield result

        # Yield summary
        all_success = all(r.success for r in results)
        yield StepResult(
            name=step.name,
            success=all_success,
            output=f"Parallel: {len(results)} steps completed",
            exit_code=0 if all_success else 1,
        )

    def _execute_condition(self, step: Condition) -> Generator[StepResult, None, None]:
        """Execute a conditional branch."""
        try:
            condition_result = step.check(self.context)
        except Exception as e:
            yield StepResult(
                name="condition",
                success=False,
                output=f"Condition check failed: {e}",
                exit_code=1,
            )
            return

        steps_to_run = step.if_true if condition_result else step.if_false

        for substep in steps_to_run:
            for result in self._execute_step(substep):
                yield result

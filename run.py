#!/usr/bin/env python3
"""AFK Agents - CLI for running Claude agents."""

import importlib.util
import sys
from pathlib import Path

import click

from utils import Mode, run_claude
from utils.context import WorkflowContext
from utils.executor import StepResult, WorkflowExecutor
from utils.workflow import Condition, Loop, Parallel, RunAgent, RunScript, Workflow

AFK_DIR = Path(__file__).parent
PROJECT_ROOT = AFK_DIR.parent
AGENTS_DIR = AFK_DIR / "agents"
WORKFLOWS_DIR = AFK_DIR / "workflows"


def get_agents() -> list[str]:
    """List all available agents."""
    agents = []
    if not AGENTS_DIR.exists():
        return agents
    for path in AGENTS_DIR.iterdir():
        if path.is_dir() and not path.name.startswith("_"):
            agent_file = path / "agent.py"
            if agent_file.exists():
                agents.append(path.name)
    return sorted(agents)


def get_workflows() -> list[str]:
    """List all available workflows."""
    workflows = []
    if not WORKFLOWS_DIR.exists():
        return workflows
    for path in WORKFLOWS_DIR.iterdir():
        if path.is_dir() and not path.name.startswith("_"):
            workflow_file = path / "workflow.py"
            if workflow_file.exists():
                workflows.append(path.name)
    return sorted(workflows)


def load_agent(name: str) -> tuple[str, Mode, list[dict], list[Path]]:
    """Load agent module and return its PROMPT, MODE, ARGS schema, and scripts."""
    agent_dir = AGENTS_DIR / name
    agent_path = agent_dir / "agent.py"

    if not agent_path.exists():
        raise click.ClickException(f"Agent '{name}' not found. Use 'afk agent list' to see available agents.")

    spec = importlib.util.spec_from_file_location(f"agent_{name}", agent_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not hasattr(module, "PROMPT"):
        raise click.ClickException(f"Agent 'agents/{name}/agent.py' missing PROMPT constant.")

    prompt = module.PROMPT
    mode = getattr(module, "MODE", Mode.NONE)
    args_schema = getattr(module, "ARGS", [])

    # Auto-discover scripts from agent's scripts directory
    scripts_dir = agent_dir / "scripts"
    scripts = []
    if scripts_dir.exists():
        for script_path in scripts_dir.iterdir():
            if script_path.is_file() and not script_path.name.startswith("."):
                scripts.append(script_path.resolve())

    return prompt, mode, args_schema, sorted(scripts)


def load_workflow(name: str) -> tuple[Workflow, Path]:
    """Load workflow module and return the Workflow object and its directory."""
    workflow_dir = WORKFLOWS_DIR / name
    workflow_path = workflow_dir / "workflow.py"

    if not workflow_path.exists():
        raise click.ClickException(f"Workflow '{name}' not found. Use 'afk workflow list' to see available workflows.")

    spec = importlib.util.spec_from_file_location(f"workflow_{name}", workflow_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not hasattr(module, "workflow"):
        raise click.ClickException(f"Workflow 'workflows/{name}/workflow.py' missing 'workflow' variable.")

    return module.workflow, workflow_dir


def parse_args(args: tuple[str, ...], schema: list[dict]) -> dict[str, str]:
    """Parse CLI args based on ARGS schema."""
    if not schema:
        return {"args": " ".join(args)} if args else {}

    result = {}
    args_list = list(args)

    # Set defaults
    for arg_def in schema:
        if "default" in arg_def:
            result[arg_def["name"]] = arg_def["default"]

    # Parse flags
    i = 0
    positional_idx = 0
    positional_args = [a for a in schema if "flag" not in a]

    while i < len(args_list):
        arg = args_list[i]
        matched = False

        for arg_def in schema:
            if "flag" in arg_def and arg == arg_def["flag"]:
                if i + 1 >= len(args_list):
                    raise click.ClickException(f"Flag {arg} requires a value")
                result[arg_def["name"]] = args_list[i + 1]
                i += 2
                matched = True
                break

        if not matched:
            if positional_idx < len(positional_args):
                result[positional_args[positional_idx]["name"]] = arg
                positional_idx += 1
            i += 1

    # Check required args
    for arg_def in schema:
        if arg_def.get("required") and arg_def["name"] not in result:
            flag_hint = f" ({arg_def['flag']})" if "flag" in arg_def else ""
            raise click.ClickException(f"Missing required argument: {arg_def['name']}{flag_hint}")

    return result


def build_agent_config(agent: str, args: tuple[str, ...]) -> dict:
    """Build the full prompt and config for an agent run."""
    prompt, mode, args_schema, scripts = load_agent(agent)

    parsed_args = parse_args(args, args_schema)
    if parsed_args:
        prompt = prompt.format(**parsed_args)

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

    return {
        "prompt": prompt,
        "mode": mode,
        "allowlist": allowlist,
        "cwd": Path.cwd(),
    }


def print_args_help(name: str, args_schema: list[dict], cmd: str):
    """Print help for an agent or workflow arguments."""
    click.echo(f"Usage: afk {cmd} {name} [OPTIONS]\n")

    if not args_schema:
        click.echo("This takes no arguments.")
        return

    click.echo("Arguments:")
    for arg_def in args_schema:
        arg_name = arg_def["name"]
        flag = arg_def.get("flag", f"<{arg_name}>")
        required = arg_def.get("required", False)
        default = arg_def.get("default")

        if "flag" in arg_def:
            arg_str = f"  {flag} <{arg_name}>"
        else:
            arg_str = f"  <{arg_name}>"

        if required:
            arg_str += "  (required)"
        elif default is not None:
            arg_str += f"  (default: {default})"

        click.echo(arg_str)


def describe_step(step, indent: int = 0) -> list[str]:
    """Generate description lines for a workflow step."""
    prefix = "  " * indent
    lines = []

    if isinstance(step, RunAgent):
        args_str = ", ".join(f"{k}={v}" for k, v in step.args.items()) if step.args else ""
        output_str = f" -> {step.output_var}" if step.output_var else ""
        lines.append(f"{prefix}[Agent] {step.name}: {step.agent}({args_str}){output_str}")

    elif isinstance(step, RunScript):
        args_str = " ".join(step.args) if step.args else ""
        output_str = f" -> {step.output_var}" if step.output_var else ""
        lines.append(f"{prefix}[Script] {step.name}: {step.script} {args_str}{output_str}")

    elif isinstance(step, Loop):
        until_str = " until <condition>" if step.until else ""
        while_str = " while <condition>" if step.while_ else ""
        lines.append(f"{prefix}[Loop] {step.name}: max={step.max_iterations}{until_str}{while_str}")
        for substep in step.steps:
            lines.extend(describe_step(substep, indent + 1))

    elif isinstance(step, Parallel):
        lines.append(f"{prefix}[Parallel] {step.name}:")
        for substep in step.steps:
            lines.extend(describe_step(substep, indent + 1))

    elif isinstance(step, Condition):
        lines.append(f"{prefix}[Condition] if <check>:")
        lines.append(f"{prefix}  if_true:")
        for substep in step.if_true:
            lines.extend(describe_step(substep, indent + 2))
        if step.if_false:
            lines.append(f"{prefix}  if_false:")
            for substep in step.if_false:
                lines.extend(describe_step(substep, indent + 2))

    return lines


# Main CLI group
@click.group()
@click.version_option(version="0.1.0")
def cli():
    """AFK - Run Claude agents and workflows."""
    pass


# Agent subcommand group
@cli.group(invoke_without_command=True)
@click.pass_context
def agent(ctx):
    """Manage and run agents."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())
        agents = get_agents()
        if agents:
            click.echo("\nAvailable agents:")
            for a in agents:
                click.echo(f"  {a}")


@agent.command("list")
def agent_list():
    """List all available agents."""
    agents = get_agents()

    if not agents:
        click.echo("No agents found. Create one at agents/<name>/agent.py")
        return

    for a in agents:
        click.echo(f"  {a}")


@agent.command("run", add_help_option=False, context_settings={"ignore_unknown_options": True, "allow_extra_args": True})
@click.argument("name")
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
@click.option("--tools", is_flag=True, help="Show tool calls and their inputs.")
def agent_run(name: str, args: tuple[str, ...], tools: bool):
    """Run an agent.

    Example: afk agent run ls
    Example: afk agent run greet Max
    """
    filtered_args = tuple(a for a in args if a != "--tools")

    if "--help" in args or "-h" in args:
        _, _, args_schema, _ = load_agent(name)
        print_args_help(name, args_schema, "agent run")
        return

    config = build_agent_config(name, filtered_args)
    _, returncode = run_claude(
        config["prompt"],
        mode=config["mode"],
        cwd=config["cwd"],
        allowlist=config["allowlist"],
        show_tools=tools,
    )
    sys.exit(returncode)


@agent.command("dry-run", add_help_option=False, context_settings={"ignore_unknown_options": True, "allow_extra_args": True})
@click.argument("name")
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
@click.option("--tools", is_flag=True, help="Show tool calls setting.")
def agent_dry_run(name: str, args: tuple[str, ...], tools: bool):
    """Show what would be executed without running.

    Example: afk agent dry-run greet Max
    """
    filtered_args = tuple(a for a in args if a != "--tools")

    if "--help" in args or "-h" in args:
        _, _, args_schema, _ = load_agent(name)
        print_args_help(name, args_schema, "agent dry-run")
        return

    config = build_agent_config(name, filtered_args)

    click.echo(f"Agent: {name}")
    click.echo(f"Working directory: {config['cwd']}")
    click.echo(f"Mode: {config['mode']}")
    click.echo(f"Show tools: {tools}")
    click.echo(f"\nAllowed tools: {', '.join(config['allowlist']) or 'none'}")
    click.echo(f"\n=== PROMPT ===\n{config['prompt']}")


# Workflow subcommand group
@cli.group(invoke_without_command=True)
@click.pass_context
def workflow(ctx):
    """Manage and run workflows."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())
        workflows = get_workflows()
        if workflows:
            click.echo("\nAvailable workflows:")
            for w in workflows:
                click.echo(f"  {w}")


@workflow.command("list")
def workflow_list():
    """List all available workflows."""
    workflows = get_workflows()

    if not workflows:
        click.echo("No workflows found. Create one at workflows/<name>/workflow.py")
        return

    for w in workflows:
        click.echo(f"  {w}")


@workflow.command("run", add_help_option=False, context_settings={"ignore_unknown_options": True, "allow_extra_args": True})
@click.argument("name")
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
@click.option("--tools", is_flag=True, help="Show tool calls and their inputs.")
def workflow_run(name: str, args: tuple[str, ...], tools: bool):
    """Run a workflow.

    Example: afk workflow run deploy
    Example: afk workflow run deploy -e prod
    """
    filtered_args = tuple(a for a in args if a != "--tools")

    wf, workflow_dir = load_workflow(name)

    if "--help" in args or "-h" in args:
        print_args_help(name, wf.args, "workflow run")
        return

    parsed_args = parse_args(filtered_args, wf.args)

    context = WorkflowContext(
        args=parsed_args,
        workflow_dir=workflow_dir,
        cwd=Path.cwd(),
    )

    executor = WorkflowExecutor(
        workflow=wf,
        context=context,
        load_agent_func=load_agent,
        run_claude_func=run_claude,
        show_tools=tools,
    )

    click.echo(f"Running workflow: {wf.name}")
    click.echo("=" * 40)

    success = True
    for result in executor.execute():
        if isinstance(result, StepResult):
            status = "OK" if result.success else "FAILED"
            click.echo(f"\n[{status}] Step: {result.name}")
            if not result.success:
                success = False

    click.echo("=" * 40)
    if success:
        click.echo("Workflow completed successfully.")
    else:
        click.echo("Workflow completed with errors.")
        sys.exit(1)


@workflow.command("dry-run", add_help_option=False, context_settings={"ignore_unknown_options": True, "allow_extra_args": True})
@click.argument("name")
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
def workflow_dry_run(name: str, args: tuple[str, ...]):
    """Show workflow steps without running.

    Example: afk workflow dry-run deploy -e prod
    """
    wf, workflow_dir = load_workflow(name)

    if "--help" in args or "-h" in args:
        print_args_help(name, wf.args, "workflow dry-run")
        return

    parsed_args = parse_args(args, wf.args)

    click.echo(f"Workflow: {wf.name}")
    click.echo(f"Workflow directory: {workflow_dir}")
    click.echo(f"Working directory: {Path.cwd()}")
    click.echo(f"Arguments: {parsed_args}")
    click.echo()
    click.echo("=== STEPS ===")

    for step in wf.steps:
        for line in describe_step(step):
            click.echo(line)


if __name__ == "__main__":
    cli()

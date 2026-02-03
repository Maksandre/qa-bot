"""Claude CLI runner with permission modes."""

import json
import subprocess
import sys
from enum import Flag, auto
from pathlib import Path

# ANSI color codes
CYAN = "\033[36m"
YELLOW = "\033[33m"
RESET = "\033[0m"


class Mode(Flag):
    """Combinable permission modes for Claude CLI."""

    NONE = 0
    EDITS = auto()  # Allow file edits by default
    WEB_SEARCH = auto()  # Allow web search by default
    YOLO = auto()  # Skip all permission prompts


def run_claude(
    prompt: str,
    *,
    mode: Mode = Mode.NONE,
    cwd: Path | None = None,
    allowlist: list[str] | None = None,
    show_tools: bool = False,
) -> tuple[str, int]:
    """Run Claude CLI with the given prompt and permission modes.

    Args:
        prompt: The prompt to send to Claude.
        mode: Combinable permission modes (Mode.EDITS | Mode.WEB_SEARCH).
        cwd: Working directory for Claude. Defaults to current directory.
        allowlist: List of tools to allow without prompting.
        show_tools: Print tool calls and their inputs.

    Returns:
        Tuple of (captured_output, exit_code).
    """
    use_color = sys.stdout.isatty()
    cmd = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages"]

    if Mode.YOLO in mode:
        cmd.append("--dangerously-skip-permissions")
    elif allowlist:
        cmd.extend(["--allowedTools", ",".join(allowlist)])

    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=cwd,
    )

    process.stdin.write(prompt)
    process.stdin.close()

    in_tool = False
    captured_output = []

    for line in process.stdout:
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
            if data.get("type") != "stream_event":
                continue

            event = data.get("event", {})
            event_type = event.get("type")

            if event_type == "content_block_start":
                block = event.get("content_block", {})
                block_type = block.get("type")

                if block_type == "tool_use" and show_tools:
                    in_tool = True
                    tool_name = block.get("name", "unknown")
                    if use_color:
                        print(f"\n{CYAN}[tool: {tool_name}]{RESET}", end="", flush=True)
                    else:
                        print(f"\n[tool: {tool_name}]", end="", flush=True)

            elif event_type == "content_block_delta":
                delta = event.get("delta", {})
                delta_type = delta.get("type")

                if delta_type == "text_delta":
                    text = delta.get("text", "")
                    print(text, end="", flush=True)
                    captured_output.append(text)

                elif delta_type == "input_json_delta" and show_tools and in_tool:
                    text = delta.get("partial_json", "")
                    if use_color:
                        print(f"{YELLOW}{text}{RESET}", end="", flush=True)
                    else:
                        print(text, end="", flush=True)

            elif event_type == "content_block_stop":
                if in_tool:
                    in_tool = False
                    print("\n", end="", flush=True)

        except json.JSONDecodeError:
            pass

    print()  # Final newline
    return "".join(captured_output), process.wait()

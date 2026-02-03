# AFK Agents

CLI for running Claude agents autonomously.

## Install

```bash
uv sync                      # install dependencies
pipx install -e . --force    # install CLI globally (editable)
```

## Usage

```bash
afk list                    # list agents
afk run <agent>             # run agent
afk run <agent> <args>      # run agent with arguments
```

## Add Agent

Create `agents/<name>/agent.py`:

```python
from utils import Mode

PROMPT = "Your prompt here"
MODE = Mode.EDITS | Mode.WEB_SEARCH  # optional, combinable
```

### Arguments

Simple (all args as one string):
```python
PROMPT = "Read the file {args} and summarize it."
# afk run summarize README.md
```

Named flags:
```python
ARGS = [
    {"name": "directory", "flag": "-d", "required": True},
    {"name": "depth", "flag": "-n", "default": "1"},
]
PROMPT = "List files in {directory} with depth {depth}"
# afk run tree -d /src -n 2
```

Positional args:
```python
ARGS = [
    {"name": "file", "required": True},
    {"name": "lines", "default": "10"},
]
PROMPT = "Show first {lines} lines of {file}"
# afk run head README.md 20
```

### Scripts

Agents can have scripts that are auto-permitted for execution:

```
agents/deploy/
├── agent.py
└── scripts/
    └── deploy.sh
```

All scripts in `agents/<name>/scripts/` are automatically available to that agent.

Scripts must be executable and have a shebang:

```bash
chmod +x scripts/deploy.sh
```

```bash
#!/bin/bash
# or #!/usr/bin/env python3, etc.
```

### Permission Modes

| Mode | Description |
|------|-------------|
| `Mode.NONE` | No auto-permissions (default) |
| `Mode.EDITS` | Allow Edit/Write |
| `Mode.WEB_SEARCH` | Allow WebSearch |
| `Mode.YOLO` | Skip all permission prompts |

Combine with `|`: `Mode.EDITS | Mode.WEB_SEARCH`

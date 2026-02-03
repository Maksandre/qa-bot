"""Workflow context for managing state during execution."""

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class WorkflowContext:
    """Context passed between workflow steps."""

    args: dict[str, str] = field(default_factory=dict)  # CLI arguments
    outputs: dict[str, str] = field(default_factory=dict)  # Step outputs (keyed by output_var)
    workflow_dir: Path = field(default_factory=Path.cwd)  # For resolving script paths
    cwd: Path = field(default_factory=Path.cwd)

    def get(self, key: str, default: str | None = None) -> str | None:
        """Get a value from outputs or args."""
        if key in self.outputs:
            return self.outputs[key]
        if key in self.args:
            return self.args[key]
        return default

    def set(self, key: str, value: str) -> None:
        """Set an output value."""
        self.outputs[key] = value

    def format_string(self, template: str) -> str:
        """Format a string with {var} placeholders from context."""
        # Combine args and outputs for formatting
        values = {**self.args, **self.outputs}

        def replace(match: re.Match) -> str:
            key = match.group(1)
            return values.get(key, match.group(0))

        return re.sub(r"\{(\w+)\}", replace, template)

    def format_args(self, args: dict[str, str]) -> dict[str, str]:
        """Format all values in a dict."""
        return {k: self.format_string(v) for k, v in args.items()}

    def format_list(self, items: list[str]) -> list[str]:
        """Format all items in a list."""
        return [self.format_string(item) for item in items]

    # File operations for shared file communication

    def _resolve_path(self, path: str) -> Path:
        """Resolve a path relative to cwd."""
        p = Path(path)
        if p.is_absolute():
            return p
        return self.cwd / p

    def read_file(self, path: str) -> str:
        """Read file content (resolves relative to cwd)."""
        resolved = self._resolve_path(path)
        return resolved.read_text()

    def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        resolved = self._resolve_path(path)
        return resolved.exists()

    def file_contains(self, path: str, pattern: str) -> bool:
        """Check if file contains pattern (regex supported)."""
        if not self.file_exists(path):
            return False
        content = self.read_file(path)
        return bool(re.search(pattern, content, re.MULTILINE))

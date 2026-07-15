#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

try:
    from ymmsl import v0_1, v0_2
    import ymmsl
except Exception as exc:  # pragma: no cover - exercised when dependency is unavailable
    v0_1 = None
    v0_2 = None
    ymmsl = None
    IMPORT_ERROR = exc
else:
    IMPORT_ERROR = None


def append_import_troubleshooting(
    message: str,
    configured_path: str | None = None,
) -> str:
    """Append YMMSL path troubleshooting notes for import-related failures."""
    looks_like_import_issue = (
        "Based on the YMMSL_PATH environment variable and Python entry points. I've searched at:"
        in message
    )

    if not looks_like_import_issue:
        return message

    path_hint = (
        f"Current YMMSL path: {configured_path}"
        if configured_path
        else "No YMMSL path is currently configured."
    )

    return "\n".join(
        [
            message,
            "",
            "Troubleshooting:",
            "- Verify the configured YMMSL path.",
            '- Run "YMMSL: Show YMMSL Path" to inspect the current value.',
            '- Update the value using "YMMSL: Set YMMSL Path".',
            f"- {path_hint}",
        ]
    )


def parse_last_line_column(text: str) -> tuple[int, int] | None:
    matches = list(
        re.finditer(
            r"line (?P<line>\d+), column (?P<column>\d+)",
            text,
        )
    )

    if not matches:
        return None

    match = matches[-1]

    return (
        int(match.group("line")) - 1,
        int(match.group("column")) - 1,
    )


@dataclass
class Diagnostic:
    """Structured diagnostic payload emitted by the validator."""

    message: str
    line: int = 0
    column: int = 0
    severity: Literal["error", "warning", "info"] = "error"

    @classmethod
    def from_message(
        cls,
        message: str,
        configured_path: str | None = None,
    ) -> "Diagnostic":
        return cls(
            message=append_import_troubleshooting(
                message,
                configured_path,
            )
        )

    @classmethod
    def from_exception(
        cls,
        exc: Exception,
        configured_path: str | None = None,
    ) -> "Diagnostic":
        message = append_import_troubleshooting(
            str(exc),
            configured_path,
        )

        return cls(
            message,
            *(parse_last_line_column(str(exc)) or (0, 0)),
        )
    @classmethod
    def from_exception_v02(
        cls,
        exc: Exception,
        configured_path: str | None = None,
    ) -> "Diagnostic":
        message = append_import_troubleshooting(
            str(exc),
            configured_path,
        )

        return cls(
            message,
            *(parse_last_line_column(str(exc)) or (0, 0)),
        )


def validate_file(path: Path) -> list[Diagnostic]:
    """Validate MyDSL content and return JSON-compatible diagnostics."""
    if not path.exists():
        return []

    configured_path = os.environ.get("YMMSL_PATH", "").strip()

    if ymmsl is None or v0_2 is None or v0_1 is None:
        return [
            Diagnostic.from_message(
                f"Unable to import ymmsl: {IMPORT_ERROR}",
                configured_path,
            )
        ]

    try:
        conf = ymmsl.load(path)
    except Exception as exc:
        return [Diagnostic.from_exception(exc, configured_path)]

    if not isinstance(conf, v0_2.Configuration):
        if isinstance(conf, v0_1.PartialConfiguration):
            try:
                conf.as_configuration().check_consistent()
            except Exception as exc:
                return [Diagnostic.from_exception(exc, configured_path)]
        return []

    try:
        v0_2.resolve(v0_2.Reference([]), conf)
        conf.check_consistent()
    except Exception as exc:
        
        
        return [Diagnostic.from_exception(exc, configured_path)]

    return []


if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else ""
    print(json.dumps([asdict(d) for d in validate_file(Path(file_path))]))

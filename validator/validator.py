#!/usr/bin/env python3
import json
import os
import sys
from typing import List, Literal
from pathlib import Path
from dataclasses import dataclass, asdict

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


@dataclass
class Diagnostic:
    """Structured diagnostic payload emitted by the validator."""

    message: str
    line: int = 0
    column: int = 0
    severity: Literal["error", "warning", "info"] = "error"


import re

import re
from typing import Optional, Tuple


import re


def append_import_troubleshooting(
    message: str, configured_path: str | None = None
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
    matches: list[re.Match[str]] = list(
        re.finditer(
            r"line (?P<line>\d+), column (?P<column>\d+)",
            text,
        )
    )

    if not matches:
        return None

    match: re.Match[str] = matches[-1]

    return (
        int(match.group("line")) - 1,
        int(match.group("column")) - 1,
    )


def validate_file(path: Path) -> List[Diagnostic]:
    """Validate MyDSL content and return JSON-compatible diagnostics."""
    if not path.exists():
        return []

    configured_path = os.environ.get("YMMSL_PATH", "").strip()

    if ymmsl is None or v0_2 is None or v0_1 is None:
        return [
            Diagnostic(
                append_import_troubleshooting(
                    f"Unable to import ymmsl: {IMPORT_ERROR}", configured_path
                )
            )
        ]

    try:
        conf = ymmsl.load(path)
    except Exception as e:
        return [
            Diagnostic(
                append_import_troubleshooting(str(e), configured_path),
                *(parse_last_line_column(str(e)) or (0, 0)),
            )
        ]
    if not isinstance(conf, v0_2.Configuration):
        if isinstance(conf, v0_1.PartialConfiguration):
            try:
                conf.as_configuration().check_consistent()
            except Exception as e:
                return [
                    Diagnostic(
                        append_import_troubleshooting(str(e), configured_path),
                        *(parse_last_line_column(str(e)) or (0, 0)),
                    )
                ]
        return []

    try:
        v0_2.resolve(v0_2.Reference([]), conf)
        conf.check_consistent()
    except Exception as e:
        return [
            Diagnostic(
                append_import_troubleshooting(str(e), configured_path),
                *(parse_last_line_column(str(e)) or (0, 0)),
            )
        ]
    return []


if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else ""
    print(json.dumps([asdict(d) for d in validate_file(Path(file_path))]))

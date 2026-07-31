from __future__ import annotations

import json
import os
import re
import sys
import traceback
import inspect

from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from types import TracebackType
from typing import Any, Callable, IO, Literal, List, Optional, Tuple, Type


import yatiml
import ymmsl

from ymmsl import io, v0_1, v0_2
from ymmsl.document import Document
from ymmsl.io import _dump


from yatiml.constructors import Constructor
import yaml

old_call = Constructor.__call__
_NODE_REGISTRY: dict[int, yaml.Node] = {}


def _register_node(obj: Any, node: yaml.Node) -> None:
    _NODE_REGISTRY[id(obj)] = node


def patched_call(self, loader, node):
    gen = old_call(self, loader, node)
    obj = next(gen)

    _register_node(obj, node)

    yield obj
    yield from gen


Constructor.__call__ = patched_call


def node_of(obj: Any) -> yaml.Node:
    node = _NODE_REGISTRY.get(id(obj))
    assert node
    return node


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
    endLine: int = 0
    endColumn: int = 0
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
            message + "".join(traceback.format_exception(exc)),
            *(parse_last_line_column(str(exc)) or (0, 0)),
        )

    @classmethod
    def from_node(
        cls,
        exc: Exception | str,
        node: yaml.Node,
        configured_path: str | None = None,
        header_only: bool = True,
    ) -> "Diagnostic":
        message = append_import_troubleshooting(
            str(exc),
            configured_path,
        )

        end_line = node.start_mark.line if header_only else node.end_mark.line
        end_column = 1000 if header_only else node.end_mark.column

        return cls(
            message,
            node.start_mark.line - 1,
            node.start_mark.column - 2,
            end_line - 1,
            end_column,
        )

    @classmethod
    def on_line(
        cls, line: int, exc: Exception | str, configured_path: str
    ) -> "Diagnostic":
        message = append_import_troubleshooting(
            str(exc),
            configured_path,
        )
        return Diagnostic(message, line, 0, line, 1000)


import re
from ymmsl import v0_2

_CONDUIT_RE = re.compile(r"^Conduit\((?P<sender>.*?) -> (?P<receiver>.*?)\)$")


def parse_conduit(text: str) -> tuple[str, str]:
    match = _CONDUIT_RE.match(text)
    if match is None:
        raise ValueError(f"Invalid conduit string: {text}")

    return (
        match.group("sender"),
        match.group("receiver"),
    )

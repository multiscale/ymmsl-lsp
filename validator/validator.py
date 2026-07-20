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

import yaml
import yatiml
import ymmsl

from yatiml.constructors import Constructor
from ymmsl import io, v0_1, v0_2
from ymmsl.document import Document
from ymmsl.io import _dump

# -----------------------------------------------------------------------------
# YAtiML node registry monkey patch
# -----------------------------------------------------------------------------

old_call = Constructor.__call__

_NODE_REGISTRY: dict[int, yaml.Node] = {}


def _register_node(obj: Any, node: yaml.Node) -> None:
    _NODE_REGISTRY[id(obj)] = node


def node_of(obj: Any) -> yaml.Node | None:
    return _NODE_REGISTRY.get(id(obj))


def patched_call(self, loader, node):
    gen = old_call(self, loader, node)
    obj = next(gen)

    _register_node(obj, node)

    yield obj
    yield from gen


Constructor.__call__ = patched_call


# -----------------------------------------------------------------------------
# Diagnostics
# -----------------------------------------------------------------------------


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


# -----------------------------------------------------------------------------
# Exception tracing helpers
# -----------------------------------------------------------------------------


def exception_path(exc: BaseException) -> list:
    path = []

    tb = exc.__traceback__
    while tb is not None:
        self_obj = tb.tb_frame.f_locals.get("self")
        if self_obj:
            path.append(self_obj)

        tb = tb.tb_next

    return path


def get_exception_object_trace() -> List:
    """Returns a list of object instances (self) involved in the current
    exception's call stack, ordered from the outermost call to the object
    that raised the exception.
    """
    exc_info: Tuple[
        Optional[Type[BaseException]],
        Optional[BaseException],
        Optional[TracebackType],
    ] = sys.exc_info()

    exc_traceback: Optional[TracebackType] = exc_info[2]
    if not exc_traceback:
        return []

    object_trace: List[Any] = []

    frames: List[inspect.FrameInfo] = inspect.getinnerframes(exc_traceback)

    for frame_info in frames:
        frame = frame_info.frame

        if "self" in frame.f_locals:
            obj: Any = frame.f_locals["self"]

            if not object_trace or object_trace[-1] is not obj:
                object_trace.append(obj)

    return object_trace


# -----------------------------------------------------------------------------
# Validation helpers
# -----------------------------------------------------------------------------


def add_errors(
    obj: Any,
    all_error: dict[yaml.Node | None, list[str]],
    errors: list[str],
):
    node = node_of(obj)
    all_error[node].extend(errors)


# -----------------------------------------------------------------------------
# Validation
# -----------------------------------------------------------------------------
def find_line(rows: list[str], header: str) -> int:
    return next((i for i, r in enumerate(rows) if r == header), 0)


def validate_file(path: Path) -> list:
    """Validate MyDSL content and return JSON-compatible diagnostics."""
    if not path.exists():
        return []

    configured_path = os.environ.get("YMMSL_PATH", "").strip()

    try:
        conf_serial = path.read_text()
        conf = ymmsl.load(conf_serial)
    except Exception as exc:
        return [Diagnostic.on_line(0, exc, configured_path)]

    if isinstance(conf, v0_1.PartialConfiguration):
        try:
            conf.as_configuration().check_consistent()
        except Exception as exc:
            node = None

            objects = get_exception_object_trace()
            for obj in objects[::-1]:
                print(obj)
                node = node_of(obj)
                if node is not None:
                    break

            if node is None:
                return [Diagnostic.on_line(0, exc, configured_path)]
            else:
                return [Diagnostic.from_node(exc, node, configured_path)]

    elif isinstance(conf, v0_2.Configuration):
        errors_by_nodes: dict[yaml.Node | None, list[str]] = defaultdict(list)
        errors_by_line: dict[int, list[str]] = defaultdict(list)
        original_conf = ymmsl.load_as(v0_2.Configuration, conf_serial)
        original_conf_rows = [r.strip() for r in conf_serial.split("\n")]

        imports_header_line = find_line(original_conf_rows, "imports:")
        custom_implementations_header_line = find_line(
            original_conf_rows, "custom_implementations:"
        )
        models_header_line = find_line(original_conf_rows, "models:")
        settings_header_line = find_line(original_conf_rows, "settings:")
        programs_header_line = find_line(original_conf_rows, "programs:")
        resources_header_line = find_line(original_conf_rows, "resources:")

        try:
            v0_2.resolve(v0_2.Reference([]), conf)

        except Exception as exc:
            if str(exc).startswith("While importing"):
                return [
                    Diagnostic.on_line(imports_header_line, str(exc), configured_path)
                ]
            return [
                Diagnostic.on_line(
                    0,
                    str(exc),
                    configured_path,
                )
            ]

        for model in original_conf.models.values():
            model_errors = model.check_consistent()
            add_errors(
                model,
                errors_by_nodes,
                [f"In model {model.name}: {e}" for e in model_errors],
            )

        model_program_check = conf._check_duplicate_implementations()
        errors_by_line[models_header_line].extend(model_program_check)
        errors_by_line[programs_header_line].extend(model_program_check)

        component_paths = conf._component_paths()

        errors_by_line[models_header_line].extend(
            conf._check_implementations_exist(component_paths)
        )

        errors_by_line[custom_implementations_header_line].extend(
            conf._check_custom_implementations(component_paths)
        )
        errors_by_line[settings_header_line].extend(
            conf._check_consistent_settings(component_paths)
        )
        errors_by_line[resources_header_line] = conf._check_resources(
            component_paths,
            None,
        )

        diagnostics: list[Diagnostic] = []

        for node, err in errors_by_nodes.items():
            if not err:
                continue
            assert node, err
            diagnostics.append(
                Diagnostic.from_node(
                    "\n".join(set(err)),
                    node,
                    configured_path,
                )
            )
        for line, err in errors_by_line.items():
            if not err:
                continue
            diagnostics.append(
                Diagnostic.on_line(
                    line,
                    "\n".join(set(err)),
                    configured_path,
                )
            )

        return diagnostics

    else:
        return [Diagnostic("Not a configuration" "This should not be able to happen")]

    return []


if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else ""

    print(json.dumps([asdict(d) for d in validate_file(Path(file_path))]))

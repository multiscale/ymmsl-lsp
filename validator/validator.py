#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, Callable, IO, Any

from yatiml.constructors import Constructor
import yaml
from collections import defaultdict

# Run monkey patch before importing ymmsl to no trigger the constrain of loader in ymmsl.io
old_call = Constructor.__call__
__yatiml_node__ = "__yatiml_node__"


def patched_call(self, loader, node):
    gen = old_call(self, loader, node)
    obj = next(gen)
    setattr(obj, __yatiml_node__, node)
    yield obj
    yield from gen


Constructor.__call__ = patched_call

from ymmsl import v0_1, v0_2
import ymmsl
from ymmsl.document import Document
from ymmsl import io
import yatiml
import traceback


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
        objects: list[Any] = [],
    ) -> "Diagnostic":
        message = append_import_troubleshooting(
            str(exc),
            configured_path,
        )

        return cls(
            str(objects) + message + "".join(traceback.format_exception(exc)),
            *(parse_last_line_column(str(exc)) or (0, 0)),
        )

    @classmethod
    def from_node(
        cls,
        exc: Exception | str,
        node: yaml.Node,
        configured_path: str | None = None,
    ) -> "Diagnostic":
        message = append_import_troubleshooting(
            str(exc),
            configured_path,
        )

        return cls(
            message,
            node.start_mark.line,
            node.start_mark.column,
            node.end_mark.line,
            node.end_mark.column,
        )


from pathlib import Path
from typing import Any, Callable, IO

import yatiml


from types import TracebackType
from typing import Any


from types import TracebackType
from typing import Any


def exception_path(exc: BaseException) -> list[object]:
    path = []

    tb = exc.__traceback__
    while tb is not None:
        self_obj = tb.tb_frame.f_locals.get("self")
        if self_obj:
            path.append(self_obj)

        tb = tb.tb_next

    return path


import inspect
import sys
from types import TracebackType
from typing import Any, List, Optional, Type, Tuple


def get_exception_object_trace() -> List[Any]:
    """Returns a list of object instances (self) involved in the current

    exception's call stack, ordered from the outermost call to the object
    that raised the exception.
    """
    # sys.exc_info() returns (type, value, traceback)
    exc_info: Tuple[
        Optional[Type[BaseException]],
        Optional[BaseException],
        Optional[TracebackType],
    ] = sys.exc_info()

    exc_traceback: Optional[TracebackType] = exc_info[2]
    if not exc_traceback:
        return []

    object_trace: List[Any] = []

    # inspect.getinnerframes returns a list of FrameInfo namedtuples
    frames: List[inspect.FrameInfo] = inspect.getinnerframes(exc_traceback)

    for frame_info in frames:
        # frame_info.frame is a types.FrameType object
        frame = frame_info.frame

        # Look for 'self' in the local variables of this frame
        if "self" in frame.f_locals:
            obj: Any = frame.f_locals["self"]

            # Avoid duplicate references if an object calls its own methods sequentially
            if not object_trace or object_trace[-1] is not obj:
                object_trace.append(obj)

    return object_trace


def node_of(obj: Any):
    return getattr(obj, __yatiml_node__, None)


def add_errors(
    obj: Any, all_error: dict[yaml.Node | None, list[str]], errors: list[str]
):
    node = node_of(obj)
    all_error[node].extend(errors)


def validate_file(path: Path) -> list[Diagnostic]:
    """Validate MyDSL content and return JSON-compatible diagnostics."""
    if not path.exists():
        return []

    configured_path = os.environ.get("YMMSL_PATH", "").strip()

    try:
        conf_serial = path.read_text()
        conf = ymmsl.load(conf_serial)
    except Exception as exc:
        return [Diagnostic.from_exception(exc, configured_path)]

    if isinstance(conf, v0_1.PartialConfiguration):
        try:
            conf.as_configuration().check_consistent()
        except Exception as exc:
            node = None
            objects = get_exception_object_trace()
            for object in objects[::-1]:
                print(object)
                node: yaml.Node | None = getattr(object, __yatiml_node__, None)
                if node is not None:
                    break
            if node is None:
                return [Diagnostic.from_exception(exc, configured_path, objects)]
            else:
                return [Diagnostic.from_node(exc, node, configured_path)]
    elif isinstance(conf, v0_2.Configuration):
        errors: dict[yaml.Node | None, list[str]] = defaultdict(list)
        try:
            v0_2.resolve(v0_2.Reference([]), conf)
        except Exception as exc:
            conf = ymmsl.load_as(v0_2.Configuration, conf_serial)  # Reload
            if str(exc).startswith("While importing"):
                for i in conf.imports:
                    node = node_of(i)
                    assert node
                    return [
                        Diagnostic.from_node("BBB" + str(exc), node, configured_path)
                    ]
            node = node_of(conf)
            assert node
            return [Diagnostic.from_node("AAA" + str(exc), node, configured_path)]
        model_program_check = conf._check_duplicate_implementations()
        for model in conf.models.values():
            model_errors = model.check_consistent()
            add_errors(
                model,
                errors,
                [f"In model {model.name}: {e}" for e in model_errors]
                + model_program_check,
            )
        for program in conf.programs.values():
            add_errors(program, errors, model_program_check)

        component_paths = conf._component_paths()
        if conf.models:
            model_node = getattr(conf.root_model(), __yatiml_node__)
            errors[model_node].extend(
                conf._check_implementations_exist(component_paths)
            )
            errors[model_node].extend(conf._check_consistent_ports(component_paths))

        ci_errors = conf._check_custom_implementations(component_paths)
        for ci in conf.custom_implementations.values():
            add_errors(ci, errors, ci_errors)

        settings_error = conf._check_consistent_settings(component_paths)
        for s in conf.settings:
            add_errors(s, errors, settings_error)

        resources_errors = conf._check_resources(component_paths, None)
        for r in conf.resources:
            add_errors(r, errors, resources_errors)

        diagnostics: list[Diagnostic] = []
        for node, err in errors.items():
            if not err:
                continue
            assert node, err
            diagnostics.append(
                Diagnostic.from_node("\n".join(set(err)), node, configured_path)
            )
        return diagnostics

    else:
        return [Diagnostic("Not a configuration" "This should not be able to happen")]

    return []


if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else ""
    print(json.dumps([asdict(d) for d in validate_file(Path(file_path))]))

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

from errors_dispatcher import dispatcher, Context
from util import Diagnostic, node_of

# -----------------------------------------------------------------------------
# YAtiML node registry monkey patch
# -----------------------------------------------------------------------------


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
        return [Diagnostic.from_exception(exc, configured_path)]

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
        diagnostics: list[Diagnostic] = []
        try:
            v0_2.resolve(v0_2.Reference([]), conf)

        except Exception as exc:
            diagnostics.extend(
                dispatcher.dispatch(
                    str(exc),
                    Context(
                        original_conf, conf_serial, configured_path, imports_header_line
                    ),
                    lambda error, context: [
                        Diagnostic.on_line(
                            imports_header_line,
                            str(error),
                            context.configured_path,
                        ),
                        Diagnostic.on_line(
                            custom_implementations_header_line,
                            str(error),
                            context.configured_path,
                        ),
                    ],
                )
            )
            return diagnostics

        for model in original_conf.models.values():
            for error in model.check_consistent():
                diagnostics.extend(
                    dispatcher.dispatch(
                        error,
                        Context(
                            original_conf,
                            conf_serial,
                            configured_path,
                            imports_header_line,
                            model,
                        ),
                        lambda error, context: Diagnostic.from_node(
                            error,
                            node_of(context.current_model),
                            context.configured_path,
                        ),
                    )
                )

        def add_line_errors(errors: list[str], backup_line: int):
            for e in errors:
                diagnostics.extend(
                    dispatcher.dispatch(
                        e,
                        Context(
                            original_conf,
                            conf_serial,
                            configured_path,
                            imports_header_line,
                        ),
                        lambda error, context, line=backup_line: Diagnostic.on_line(
                            line, error, context.configured_path
                        ),
                    )
                )

        add_line_errors(conf._check_duplicate_implementations(), models_header_line)
        add_line_errors(conf._check_duplicate_implementations(), programs_header_line)

        component_paths = conf._component_paths()

        add_line_errors(
            conf._check_implementations_exist(component_paths), models_header_line
        )

        add_line_errors(
            conf._check_custom_implementations(component_paths),
            custom_implementations_header_line,
        )

        add_line_errors(
            conf._check_consistent_settings(component_paths), settings_header_line
        )

        add_line_errors(
            conf._check_resources(
                component_paths,
                None,
            ),
            resources_header_line,
        )

        return diagnostics

    else:
        return [Diagnostic("Not a configuration" "This should not be able to happen")]

    return []


if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else ""

    print(json.dumps([asdict(d) for d in validate_file(Path(file_path))]))

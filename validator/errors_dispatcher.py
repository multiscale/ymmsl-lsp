import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from util import Diagnostic, parse_conduit, node_of
from ymmsl import v0_2
from typing import TypeAlias


@dataclass(slots=True)
class Context:
    conf: v0_2.Configuration
    seralized_conf: str
    configured_path: str
    imports_line: int
    current_model: v0_2.Model | None = None


class Errors(Enum):
    INCOMING_MODEL_PORT_MISSING = re.compile(
        r"^Conduit (?P<conduit>.*?) refers to an incoming model port "
        r"(?P<port>.*?) that does not exist\.$"
    )

    SENDING_COMPONENT_MISSING = re.compile(
        r"^Conduit (?P<conduit>.*?) refers to a component named "
        r"(?P<component>.*?), which is not present in the model\.$"
    )

    SENDING_PORT_MISSING_OR_WRONG_TYPE = re.compile(
        r"^Conduit (?P<conduit>.*?) refers to a sending port named "
        r"(?P<port>.*?), which is not present on sending component "
        r"(?P<component>.*?), or is not an O_I or O_F port\.$"
    )

    RECEIVING_MODEL_PORT_MISSING = re.compile(
        r"^Conduit (?P<conduit>.*?) refers to an incoming model port "
        r"(?P<port>.*?) that does not exist\.$"
    )

    RECEIVING_COMPONENT_MISSING = re.compile(
        r"^Conduit (?P<conduit>.*?) refers to a component named "
        r"(?P<component>.*?), which is not present in the model\.$"
    )

    RECEIVING_PORT_MISSING_OR_WRONG_TYPE = re.compile(
        r"^Conduit (?P<conduit>.*?) refers to a receiving port named "
        r"(?P<port>.*?), which is not present on receiving component "
        r"(?P<component>.*?), or is not an F_INIT or S port\.$"
    )

    DUPLICATE_PROGRAM_AND_MODEL_NAME = re.compile(
        r"^There is a program named (?P<program>.*?) and also a model named "
        r"(?P<model>.*?), which is not allowed$"
    )

    COMPONENT_MISSING_IMPLEMENTATION = re.compile(
        r"^Component (?P<component>.*?) is not marked optional, "
        r"and does not have an implementation\.$"
    )

    IMPLEMENTATION_NOT_FOUND = re.compile(
        r'^Component "(?P<component>.*?)" has implementation '
        r'"(?P<implementation>.*?)", but no program or model with that name '
        r"was given\. Did you forget to import it\?$"
    )

    CUSTOM_IMPLEMENTATION_INVALID_PATH = re.compile(
        r"^A custom implementation is specified for component "
        r"(?P<component>.*?), but no such component is present in the model\.$"
    )

    TOO_MANY_INCONSISTENT_SETTINGS = re.compile(
        r"^Another (?P<count>\d+) inconsistent settings were found\. "
        r"Is (?P<implementation>.*?) the correct implementation for "
        r"component (?P<component>.*?)\?$"
    )

    COMPONENT_MISSING_RESOURCE_REQUEST = re.compile(
        r"^Component (?P<component>.*?) is missing a resource request$"
    )

    MPI_IMPLEMENTATION_NON_MPI_RESOURCES = re.compile(
        r"^Component (?P<component>.*?) has implementation "
        r"(?P<implementation>.*?), which has an MPI execution model, "
        r"but the resources requested for it do not ask for MPI processes\.$"
    )

    NON_MPI_IMPLEMENTATION_MPI_RESOURCES = re.compile(
        r"^Component (?P<component>.*?) has implementation "
        r"(?P<implementation>.*?), which has a non-MPI execution model, "
        r"but the resources requested for it ask for MPI processes\.$"
    )
    IMPORT_IMPLEMENTATION_NOT_FOUND = re.compile(
        r"^While importing (?P<implementation>\S+) from (?P<module>\S+) in <main>:\n"
        r"In (?P<file>.*?):\n"
        r"\s+Implementation \S+ not found\. "
        r"Did you mean any of these\?(?:\n\s+- .*)*$",
        re.MULTILINE,
    )
    IMPORT_MODULE_NOT_FOUND = re.compile(
        r"^While importing (?P<implementation>\S+) from (?P<module>\S+) in <main>:\n"
        r"\s+Failed to find a file .*?\.ymmsl for module (?P<module2>\S+)\."
        r"(?:.*)*$",
        re.MULTILINE,
    )


Handler: TypeAlias = Callable[
    [str, dict[str, Any], Context], Diagnostic | list[Diagnostic]
]


class ErrorDispatcher:
    def __init__(self):
        self._handlers: dict[Errors, Handler] = {}

    def register(self, error: Errors):
        def decorator(func: Handler):
            self._handlers[error] = func
            return func

        return decorator

    def dispatch(
        self,
        message: str,
        context: Context,
        default: Callable[[str, Context], Diagnostic | list[Diagnostic]],
    ) -> list[Diagnostic]:

        exc = ""
        for error, handler in self._handlers.items():
            match = error.value.match(message)

            if match:
                try:
                    d = handler(
                        message,
                        match.groupdict(),
                        context,
                    )
                    return d if isinstance(d, list) else [d]
                except Exception as e:
                    exc = str(e)
                    break

        d = default(
            message,
            context,
        )
        d = d if isinstance(d, list) else [d]
        d.extend(
            [
                Diagnostic(
                    "Failed to find locate exact line number, using fallback.\n" + exc,
                    a.line,
                    a.column,
                    a.endLine,
                    a.endColumn,
                    "info",
                )
                for a in d
            ]
        )
        return d if isinstance(d, list) else [d]


dispatcher = ErrorDispatcher()


def from_conduit(msg: str, context: Context, sender: str, receiver: str) -> Diagnostic:
    assert context.current_model
    node = node_of(context.current_model)
    model_raw = context.seralized_conf.split("\n")[
        node.start_mark.line : node.end_mark.line
    ]

    index_start = next(
        i for i, r in enumerate(model_raw) if r.strip().startswith(sender)
    )
    index_end = next(i for i, r in enumerate(model_raw[index_start + 1 :]) if ":" in r)

    return Diagnostic(
        msg,
        node.start_mark.line + index_start,
        0,
        node.start_mark.line + index_start + index_end,
        1000,
    )


@dispatcher.register(Errors.INCOMING_MODEL_PORT_MISSING)
def handle_incoming_model_port_missing(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    sender, receiver = parse_conduit(groups["conduit"])
    assert context.current_model
    return from_conduit(msg, context, sender, receiver)


@dispatcher.register(Errors.SENDING_COMPONENT_MISSING)
def handle_sending_component_missing(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    sender, receiver = parse_conduit(groups["conduit"])
    assert context.current_model
    return from_conduit(msg, context, sender, receiver)


def from_comp(
    msg: str, model: v0_2.Model, configured_path: str, comp: str
) -> Diagnostic:
    real_comp = model.components[v0_2.Reference(comp)]
    return Diagnostic.from_node(msg, node_of(real_comp), configured_path)


@dispatcher.register(Errors.SENDING_PORT_MISSING_OR_WRONG_TYPE)
def handle_sending_port_missing_or_wrong_type(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    sender, receiver = parse_conduit(groups["conduit"])
    assert context.current_model
    component = groups["component"]

    return [
        from_conduit(msg, context, sender, receiver),
        from_comp(msg, context.current_model, context.configured_path, component),
    ]


@dispatcher.register(Errors.RECEIVING_MODEL_PORT_MISSING)
def handle_receiving_model_port_missing(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    assert context.current_model
    return from_conduit(msg, context, *parse_conduit(groups["conduit"]))


@dispatcher.register(Errors.RECEIVING_COMPONENT_MISSING)
def handle_receiving_component_missing(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    assert context.current_model
    return from_conduit(msg, context, *parse_conduit(groups["conduit"]))


@dispatcher.register(Errors.RECEIVING_PORT_MISSING_OR_WRONG_TYPE)
def handle_receiving_port_missing_or_wrong_type(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    sender, receiver = parse_conduit(groups["conduit"])
    assert context.current_model
    component = groups["component"]

    return [
        from_conduit(msg, context, sender, receiver),
        from_comp(msg, context.current_model, context.configured_path, component),
    ]


@dispatcher.register(Errors.DUPLICATE_PROGRAM_AND_MODEL_NAME)
def handle_duplicate_program_and_model_name(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    program = groups["program"]
    model = groups["model"]
    real_program = context.conf.programs.get(v0_2.Reference(program), None)
    real_model = context.conf.models.get(v0_2.Reference(model), None)

    return [
        (
            Diagnostic.from_node(msg, node_of(real_program), context.configured_path)
            if real_program
            else Diagnostic.on_line(context.imports_line, msg, context.configured_path)
        ),
        (
            Diagnostic.from_node(msg, node_of(real_model), context.configured_path)
            if real_model
            else Diagnostic.on_line(context.imports_line, msg, context.configured_path)
        ),
    ]


@dispatcher.register(Errors.COMPONENT_MISSING_IMPLEMENTATION)
def handle_component_missing_implementation(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]
    assert context.current_model
    return from_comp(msg, context.current_model, context.configured_path, component)


@dispatcher.register(Errors.IMPLEMENTATION_NOT_FOUND)
def handle_implementation_not_found(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic:
    component = groups["component"]
    implementation = groups["implementation"]
    model_name, comp_name = component.split(".")
    model = context.conf.models[v0_2.Reference(model_name)]
    comp = model.components[v0_2.Reference(comp_name)]
    node = node_of(comp)
    lines = context.seralized_conf.splitlines()[
        node.start_mark.line : node.end_mark.line
    ]
    line_number = next(
        i for i, l in enumerate(lines) if l.strip().startswith("implementation:")
    )

    return Diagnostic(
        msg,
        node.start_mark.line + line_number,
        0,
        node.start_mark.line + line_number,
        1000,
    )


def from_ci(msg: str, context: Context, ci: str) -> Diagnostic:
    real_ci = context.conf.custom_implementations[v0_2.Reference(ci)]
    return Diagnostic.from_node(msg, node_of(real_ci), context.configured_path)


# @dispatcher.register(Errors.CUSTOM_IMPLEMENTATION_INVALID_PATH)
def handle_custom_implementation_invalid_path(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]

    return from_ci(msg, context, component)


# @dispatcher.register(Errors.TOO_MANY_INCONSISTENT_SETTINGS)
def handle_too_many_inconsistent_settings(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    count = groups["count"]
    implementation = groups["implementation"]
    component = groups["component"]

    return Diagnostic(message=msg)


# @dispatcher.register(Errors.COMPONENT_MISSING_RESOURCE_REQUEST)
def handle_component_missing_resource_request(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]

    return Diagnostic(message=msg)


# @dispatcher.register(Errors.MPI_IMPLEMENTATION_NON_MPI_RESOURCES)
def handle_mpi_implementation_non_mpi_resources(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]
    implementation = groups["implementation"]

    return Diagnostic(message=msg)


# @dispatcher.register(Errors.NON_MPI_IMPLEMENTATION_MPI_RESOURCES)
def handle_non_mpi_implementation_mpi_resources(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]
    implementation = groups["implementation"]

    return Diagnostic(message=msg)


def find_import(
    context: Context,
    implementation: str,
    module: str,
) -> tuple[int, str, int, int]:
    for line_no, line in enumerate(context.seralized_conf.splitlines()):
        if "-" not in line:
            continue

        words = line.split("-", 1)[1].strip().split()
        module_text = words[1]
        implementation_text = words[-1]

        if implementation == implementation_text and module == module_text:
            return (
                line_no,
                line,
                line.index(module_text),
                line.index(implementation_text),
            )

    raise Exception(f"Could not find import '{implementation}' from '{module}'")


@dispatcher.register(Errors.IMPORT_IMPLEMENTATION_NOT_FOUND)
def handle_import_implementation_not_found(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic:
    implementation = groups["implementation"]
    module = groups["module"]

    line_no, _, _, implementation_col = find_import(
        context,
        implementation,
        module,
    )

    return Diagnostic(
        msg,
        line_no,
        implementation_col,
        line_no,
        implementation_col + len(implementation),
    )


@dispatcher.register(Errors.IMPORT_MODULE_NOT_FOUND)
def handle_import_module_not_found(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic:
    implementation = groups["implementation"]
    module = groups["module"]

    line_no, _, module_col, _ = find_import(
        context,
        implementation,
        module,
    )

    return Diagnostic(
        msg,
        line_no,
        module_col,
        line_no,
        module_col + len(module),
    )

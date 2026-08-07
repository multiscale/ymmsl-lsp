import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from .util import Diagnostic, parse_conduit, node_of
from ymmsl import v0_2
from typing import TypeAlias
import traceback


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
        r"\s+Implementation (?P=implementation) not found\. "
        r"Did you mean (?P<suggestion>.*?)(?:\n\s+- .*)*$",
        re.MULTILINE,
    )
    IMPORT_MODULE_NOT_FOUND = re.compile(
        r"^While importing (?P<implementation>\S+) from (?P<module>\S+) in <main>:\n"
        r"\s+Failed to find a file .*?\.ymmsl for module (?P<module2>\S+)\."
        r"(?:.*)*$",
        re.MULTILINE,
    )
    CUSTOM_IMPLEMENTATION_COMPONENT_NOT_FOUND = re.compile(
        r'^.*?In custom_implementations "?'
        r'(?P<component_ref>[^":]+): '
        r'(?P<custom_implementation>[^"]+)'
        r'"?: '
        r'(?P<parent_component>[^"]+) is implemented by '
        r'(?P<parent_implementation>[^"]+), '
        r"which does not have a component named "
        r'(?P<wrong_component>[^".]+)\.'
        r".*$",
        re.MULTILINE | re.DOTALL,
    )

    UNKNOWN_CUSTOM_IMPLEMENTATION = re.compile(
        r'^.*?Unknown implementation "(?P<custom_implementation>\S+)" '
        r"in custom_implementations "
        r'"(?P<parent_component>\S+)\.(?P<component>\S+): '
        r'(?P=custom_implementation)"\. '
        r"Did you mean (?P<suggestion>\S+)\?$",
        re.MULTILINE | re.DOTALL,
    )
    UNKNOWN_CUSTOM_IMPLEMENTATION_MODEL = re.compile(
        r'^.*?Unknown model "(?P<model>\S+)" '
        r"in custom_implementations "
        r'"(?P<component_ref>\S+): '
        r'(?P<custom_implementation>\S+)". ',
        re.MULTILINE | re.DOTALL,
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
                    exc = traceback.format_exc()
                    break

        d = default(
            message,
            context,
        )
        d = d if isinstance(d, list) else [d]
        d.extend(
            [
                Diagnostic(
                    "Failed to locate exact line number, using fallback.\n" + exc,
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


def from_conduit(
    msg: str, context: Context, sender: str, receiver: str
) -> list[Diagnostic]:
    assert context.current_model
    node = node_of(context.current_model)
    rows_conf = context.seralized_conf.split("\n")

    model_raw = rows_conf[node.start_mark.line : node.end_mark.line]

    conduit_header_index = next(
        i for i, l in enumerate(model_raw) if l.strip() == "conduits:"
    )

    conduits_raw = model_raw[conduit_header_index : node.end_mark.line]

    sender_index = None
    receiver_index = None
    for i, r in enumerate(conduits_raw):
        line = r.strip()
        if line.startswith(sender):
            sender_index = i
            if receiver in line:
                receiver_index = i
                break
        elif sender_index is not None and receiver in line:
            receiver_index = i
            break
    if sender_index is None:
        raise Exception(f"Could not find the sender {sender}")
    if receiver_index is None:
        raise Exception(f"Could not find the receiver {receiver}")

    return [
        Diagnostic.on_line(
            sender_index + conduit_header_index + node.start_mark.line,
            msg,
            context.configured_path,
        ),
    ] + [
        Diagnostic.on_line(
            receiver_index + conduit_header_index + node.start_mark.line,
            msg,
            context.configured_path,
        )
    ] * (
        sender_index != receiver_index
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
        *from_conduit(msg, context, sender, receiver),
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
        *from_conduit(msg, context, sender, receiver),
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


def from_ci(
    msg: str, context: Context, comp_ref: str, impl: str | None = None
) -> Diagnostic:
    lines = context.seralized_conf.splitlines()
    ci_header_index = next(
        i for i, l in enumerate(lines) if l.strip() == "custom_implementations:"
    )
    ci_line = None
    full_statement = f"{comp_ref}: {impl}"
    for i, l in enumerate(lines[ci_header_index:]):
        if full_statement == l.strip():
            ci_line = i
    if ci_line is None:
        raise Exception(
            f"Could not find {full_statement} in {context.conf.custom_implementations}"
        )
    return Diagnostic.on_line(ci_header_index + ci_line, msg, context.configured_path)


@dispatcher.register(Errors.CUSTOM_IMPLEMENTATION_INVALID_PATH)
def handle_custom_implementation_invalid_path(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]

    d = from_ci(msg, context, component)
    d.column = context.seralized_conf.splitlines()[d.line].index(component)
    d.endColumn = d.column + len(component)
    return d


@dispatcher.register(Errors.TOO_MANY_INCONSISTENT_SETTINGS)
def handle_too_many_inconsistent_settings(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    index = next(
        (
            i
            for i, l in enumerate(context.seralized_conf.splitlines())
            if l.strip() == "settings:"
        ),
        None,
    )
    if index is None:
        raise Exception("Could not find settings in configuration")

    return Diagnostic.on_line(index, msg, context.configured_path)


@dispatcher.register(Errors.COMPONENT_MISSING_RESOURCE_REQUEST)
def handle_component_missing_resource_request(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]

    recourses_index = next(
        (
            i
            for i, l in enumerate(context.seralized_conf.splitlines())
            if l.strip() == "recourses:"
        ),
        0,
    )
    return Diagnostic.on_line(recourses_index, msg, context.configured_path)


def from_resource(msg: str, context: Context, comp_ref: str) -> Diagnostic:
    if v0_2.Reference(comp_ref) not in context.conf.resources.keys():
        raise Exception(
            f"ResourceRequirement for component {comp_ref} could not be found in {context.conf.resources.keys()}"
        )
    resource = context.conf.resources[v0_2.Reference(comp_ref)]
    node = node_of(resource)
    return Diagnostic.from_node(msg, node, context.configured_path)


@dispatcher.register(Errors.MPI_IMPLEMENTATION_NON_MPI_RESOURCES)
def handle_mpi_implementation_non_mpi_resources(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]

    return from_resource(msg, context, component)


@dispatcher.register(Errors.NON_MPI_IMPLEMENTATION_MPI_RESOURCES)
def handle_non_mpi_implementation_mpi_resources(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic | list[Diagnostic]:
    component = groups["component"]
    implementation = groups["implementation"]

    return from_resource(msg, context, component)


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
            impl_index = line.index("implementation")
            return (
                line_no,
                line,
                line.index(module_text, 0, impl_index),
                line.index(implementation_text, impl_index),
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


@dispatcher.register(Errors.CUSTOM_IMPLEMENTATION_COMPONENT_NOT_FOUND)
def handle_custom_implementation_component_not_found(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic:
    component_ref = groups["component_ref"]
    custom_implementation = groups["custom_implementation"]
    wrong_component = groups["wrong_component"]
    d = from_ci(msg, context, component_ref, custom_implementation)
    d.column = context.seralized_conf.splitlines()[d.line].index(wrong_component)
    d.endColumn = d.column + len(wrong_component)
    return d


@dispatcher.register(Errors.UNKNOWN_CUSTOM_IMPLEMENTATION)
def handle_unknown_custom_implementation(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic:
    parent_component = groups["parent_component"]
    component = groups["component"]
    custom_implementation = groups["custom_implementation"]

    d = from_ci(msg, context, f"{parent_component}.{component}", custom_implementation)
    real_comp, real_impl = context.seralized_conf.splitlines()[d.line].split(":")
    d.column = len(real_comp) + real_impl.index(custom_implementation) + 1
    d.endColumn = d.column + len(real_comp)
    return d


@dispatcher.register(Errors.UNKNOWN_CUSTOM_IMPLEMENTATION_MODEL)
def handle_unknown_custom_implementation_model(
    msg: str,
    groups: dict[str, str],
    context: Context,
) -> Diagnostic:
    non_found_model = groups["model"]
    component_ref = groups["component_ref"]
    custom_implementation = groups["custom_implementation"]

    d = from_ci(msg, context, component_ref, custom_implementation)
    d.column = context.seralized_conf.splitlines()[d.line].index(non_found_model)
    d.endColumn = d.column + len(non_found_model)
    return d

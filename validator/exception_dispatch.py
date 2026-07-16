from pathlib import Path
import json

store: list[tuple[str, str]] = [
    tuple(item)
    for item in json.loads(
        (Path(__file__).parent / "store.json").read_text(encoding="utf-8")
    )
]

from dataclasses import dataclass
from re import Pattern
import re
from typing import Callable, Any

dispatch: dict[str, Callable[..., tuple[int, int]]] = {
    """KeyError('No port named "{}" was found'.format(port_name))""": lambda ymmsl_file, port_name: (
        1,
        1,
    ),
    """RuntimeError('Invalid ports specification: port "{}" is specified more than once. Port names must be unique within the component.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Component implementation {} contains a subscript, which is not allowed.'.format(self.name))""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Senders and receivers in conduits must have a component name, a period, and then a port name and optionally a slot. Reference {} is missing either the component or the port. Did you perhaps type a comma or an underscore instead of a period? It should be "component.port"'.format(ref))""": lambda ymmsl_file, ref: (
        1,
        1,
    ),
    """RuntimeError('Unknown sending component "{}" of {}'.format(scomp, conduit))""": lambda ymmsl_file, scomp, conduit: (
        1,
        1,
    ),
    """RuntimeError('Unknown receiving component "{}" of {}'.format(rcomp, conduit))""": lambda ymmsl_file, rcomp, conduit: (
        1,
        1,
    ),
    """RuntimeError('Invalid conduit "{}": component "{}" does not have a sending port "{}"'.format(conduit, scomp, sport))""": lambda ymmsl_file, conduit, scomp, sport: (
        1,
        1,
    ),
    """RuntimeError('Invalid conduit "{}": component "{}" does not have a receiving port "{}"'.format(conduit, rcomp, rport))""": lambda ymmsl_file, conduit, rcomp, rport: (
        1,
        1,
    ),
    """RuntimeError('Receiving port "{}" is connected by multiple conduits.'.format(conduit.receiver))""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Reference {} contains a subscript that is not at the end, which is not allowed in conduits.'.format(ref))""": lambda ymmsl_file, ref: (
        1,
        1,
    ),
    """ValueError('Subscript must be either an int or a slice')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError("Reference objects are immutable, please don't try to change them.")""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Identifiers must consist only of lower- and uppercase letters, digits and underscores, must start with a letter or an underscore, and must not be empty. "{}" is therefore invalid.'.format(self.data))""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('The first part of a Reference must be an Identifier')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError("Invalid character '{}' encountered in Reference {}".format(text[cur_op], text))""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """ValueError('Missing closing bracket in Reference {}'.format(text))""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """ValueError("Invalid index '{}' in {}, expected an int".format(text[cur_op + 1:close_bracket], text))""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """ValueError(f'Invalid every {every} in checkpoint range: must be larger than 0.')""": lambda ymmsl_file, every: (
        1,
        1,
    ),
    """ValueError(f'Invalid start {start} and stop {stop} incheckpoint range: stop cannot be smaller than start.')""": lambda ymmsl_file, start, stop: (
        1,
        1,
    ),
    """ValueError('Model, implementations or resources are missing from the configuration.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError('Model component {} is missing an implementation'.format(comp))""": lambda ymmsl_file, comp: (
        1,
        1,
    ),
    """RuntimeError('Model component {} is missing a resource allocation.'.format(comp))""": lambda ymmsl_file, comp: (
        1,
        1,
    ),
    """RuntimeError('Model component {}\'s implementation does not specify MPI, but mpi_processes are specified in its resources. Please either set "execution_model" to an MPI model, or specify a number of threads.'.format(comp))""": lambda ymmsl_file, comp: (
        1,
        1,
    ),
    """RuntimeError('Model component {}\'s implementation specifies MPI, but threads are specified in its resources. Please either set "execution_model" to "direct", or specify a number of mpi processes.'.format(comp))""": lambda ymmsl_file, comp: (
        1,
        1,
    ),
    """yatiml.RecognitionError('Please specify either "threads" or "mpi_processes".')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(f'In {name}, neither a script nor an executable was given. Please specify either a script, or the other parameters.')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """RuntimeError(f"When creating an Implementation, script was specified together with the arguments {', '.join(err_arg)}, which is not supported, as they are supposed to be inside the script if there is one. Please use either a script or the arguments listed above.")""": lambda ymmsl_file: (
        1,
        1,
    ),
    """TypeError(f'Unsupported document type {cur_type}')""": lambda ymmsl_file, cur_type: (
        1,
        1,
    ),
    """ValueError(f'Unsupported to_type {to_type}')""": lambda ymmsl_file, to_type: (
        1,
        1,
    ),
    """DowngradeError('The requested version is not supported. Are you trying to downgrade?')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Component implementation {} contains a subscript, which is not allowed.'.format(self.name))""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(f'In {name}, neither a script nor an executable was given. Please specify either a script, or the other parameters.')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """RuntimeError(f"When creating a Program, script was specified together with arguments {', '.join(err_arg)}, which is not supported, as they are supposed to be inside the script if there is one. Please use either a script or the arguments listed above.")""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Senders and receivers in conduits must have either a port name, or a component name, a period, and then a port name.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Cannot specify filters both in receiver and in filters')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError(f'Reference {ref} contains a subscript, which is not allowed in conduits.')""": lambda ymmsl_file, ref: (
        1,
        1,
    ),
    """ValueError(f'There are {num_conflicts + 1} components named {c1.name}.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(f'Invalid conduit filter "{f}"')""": lambda ymmsl_file, f: (1, 1),
    """TypeError(f'Entrypoint {entrypoint.value} is not a string')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(ctx.trace() + f'    Unknown model "{base_model_name}" in custom_implementations "{key}: {value}". {impl_hint_msg(base_model_name)}')""": lambda ymmsl_file, base_model_name, key, value: (
        1,
        1,
    ),
    """RuntimeError(ctx.trace() + f'    Unknown implementation "{value}" in custom_implementations "{key}: {value}". {impl_hint_msg(value)}')""": lambda ymmsl_file, value, key: (
        1,
        1,
    ),
    """RuntimeError(ctx.trace() + f'    In custom_implementations "{key}: {value}": [i] instance selectors are invalid in custom_implementations.')""": lambda ymmsl_file, key, value: (
        1,
        1,
    ),
    """RuntimeError(ctx.trace() + f'    In custom_implementations "{key}: {value}": {base_model_name + path[:-1]} is implemented by {m.name}, which does not have a component named {path[-1]}. ' + impl_hint_msg(Reference([path[-1]]), [str(k) for k in m.components.keys()]))""": lambda ymmsl_file, key, value: (
        1,
        1,
    ),
    """RuntimeError(msg)""": lambda ymmsl_file: (1, 1),
    """RuntimeError(f"Error while loading the entrypoint '{entrypoint.value}' (from {(entrypoint.dist.name if entrypoint.dist else '<unknown>')})")""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(msg)""": lambda ymmsl_file: (1, 1),
    """RuntimeError(ctx.trace() + f'    Invalid path in custom_implementations "{key}". Only component names are allowed here.')""": lambda ymmsl_file, key: (
        1,
        1,
    ),
    """RuntimeError(ctx.trace() + f'    In custom_implementations {key}: {value}: {{base_model_name + path[:i]}} is implemented by {{m.name}}, which does not have a component named {str(component)}.')""": lambda ymmsl_file, key, value: (
        1,
        1,
    ),
    """RuntimeError(ctx.trace() + f'    In custom_implementations "{key}: {value}": {base_model_name + path[:i + 1]} has implementation {orig_impl}, which does not have a component named {path[i + 1]} in it.')""": lambda ymmsl_file, key, value, orig_impl: (
        1,
        1,
    ),
    """RuntimeError(msg)""": lambda ymmsl_file: (1, 1),
    """RuntimeError(msg)""": lambda ymmsl_file: (1, 1),
    """ValueError('Cannot concatenate an absolute Timeline onto another one')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """ValueError('Both a list of ports and per-operator ports were given. Please use either, not both.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(f'Invalid ports specification: port "{name}" is specified more than once. Port names must be unique within the object they are on.')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """RuntimeError(f'Invalid operator "{tl_tag}". Please use f_init, o_i, s, or o_f, or prepend a + to the timeline name.')""": lambda ymmsl_file, tl_tag: (
        1,
        1,
    ),
    """RuntimeError(f"Found additional keys {','.join(additional_keys)} under timeline {tl_tag}. Only o_i and s can be specified here.")""": lambda ymmsl_file, tl_tag: (
        1,
        1,
    ),
    """ValueError(f'Port name "{name}" is not a valid identifier. {e}')""": lambda ymmsl_file, name, e: (
        1,
        1,
    ),
    """yatiml.SeasoningError('Invalid setting type')""": lambda ymmsl_file: (1, 1),
    """RuntimeError(f'Empty description for setting {name}')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """ValueError(f'Invalid setting type [] for "{name}"')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """ValueError(f'The description of "{name}" gives a type, rather than a description')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """ValueError(f'Invalid setting type [[]] for "{name}"')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """ValueError(f'Neither a type nor a description was given for "{name}"')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """yatiml.SeasoningError('Invalid setting type')""": lambda ymmsl_file: (1, 1),
    """ValueError(f'Neither a type nor a description was given for "{name}"')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """ValueError(f'''If type is not given, then description must start with the setting's type, which is not the case for "{name}"''')""": lambda ymmsl_file, name: (
        1,
        1,
    ),
    """RuntimeError(f'Multiple models were found in this configuration that are not used as implementations:\n\n- {models}')""": lambda ymmsl_file, models: (
        1,
        1,
    ),
    """RuntimeError('Multiple ymmsl files containing models specified. Please use the import functionality instead.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(f"Multiple programs with the same name were found. Please ensure that all programs have a unique name. The duplicate names were: {', '.join(map(str, overlap))}.")""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError('The configuration is internally inconsistent. The following problems were found:\n- ' + '\n- '.join(errors))""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError('No model was found in this configuration.')""": lambda ymmsl_file: (
        1,
        1,
    ),
    """RuntimeError(f'The selected model "{selected_model}" could not be found in this configuration. The following models are present:\n- {models}')""": lambda ymmsl_file, selected_model, models: (
        1,
        1,
    ),
    """ValueError(f'Found two {typs} that are both named "{impl.name}"')""": lambda ymmsl_file, typs: (
        1,
        1,
    ),
    """RuntimeError(msg)""": lambda ymmsl_file: (1, 1),
    """RuntimeError(f'Import statement "{text}" does not start with "from".\n' + help_text)""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """RuntimeError(f'Import statement "{text}" does not have "import" part.\n' + help_text)""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """RuntimeError(f'Import statement "{text}" does not specify which kind of thing to import.\n' + help_text)""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """RuntimeError(f'Import statement "{text}" does not specify the name of the thing to import.\n' + help_text)""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """RuntimeError(f'Extra text found at end of import statement "{text}".\n' + help_text)""": lambda ymmsl_file, text: (
        1,
        1,
    ),
    """ValueError(f'{kind} is not a valid kind of object to import. Try "implementation" instead to import a program or a model.')""": lambda ymmsl_file, kind: (
        1,
        1,
    ),
}




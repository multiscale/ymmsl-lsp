from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RegexContext:
    seen_names: set[str]


def capture(name: str, ctx: RegexContext) -> str:
    if name in ctx.seen_names:
        return f"(?P={name})"

    ctx.seen_names.add(name)
    return f"(?P<{name}>.*?)"


def to_regex(node: ast.AST, ctx: RegexContext) -> str:
    match node:
        case ast.Constant(value=str(text)):
            return re.escape(text)

        case ast.JoinedStr(values=values):
            parts: list[str] = []

            for value in values:
                match value:
                    case ast.Constant(value=text):
                        parts.append(re.escape(str(text)))

                    case ast.FormattedValue(value=ast.Name(id=name)):
                        parts.append(capture(name, ctx))

                    case ast.FormattedValue():
                        parts.append("(.*?)")

            return "".join(parts)

        case ast.BinOp(left=left, op=ast.Add(), right=right):
            return to_regex(left, ctx) + to_regex(right, ctx)

        case ast.Call(
            func=ast.Attribute(value=template, attr="format"),
            args=args,
        ):
            regex = to_regex(template, ctx)

            for arg in args:
                if isinstance(arg, ast.Name):
                    replacement = capture(arg.id, ctx)
                else:
                    replacement = "(.*?)"

                regex = regex.replace(r"\{\}", replacement, 1)

            return regex

        case _:
            return "(.*?)"


def exception_regex(exc: ast.Call) -> str:
    assert exc.args
    ctx = RegexContext(set())
    return f"^{to_regex(exc.args[0], ctx)}$"


def collect_raise_expressions(root: Path) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []

    for file in root.rglob("*.py"):
        try:
            tree = ast.parse(
                file.read_text(encoding="utf-8"),
                filename=str(file),
            )
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                results.append(
                    (
                        ast.unparse(node.exc),
                        exception_regex(node.exc),
                    )
                )

    return results


def print_dispatch(store):
    texts = ["{"]
    for s in store:
        texts.append(
            f'"""{s[0]}""": lambda {",".join(["ymmsl_file"] + list(re.compile(s[1]).groupindex.keys()))}: (1, 1), '
        )
    texts.append("}")
    return "\n".join(texts)


if __name__ == "__main__":
    import ymmsl

    store = collect_raise_expressions(Path(ymmsl.__file__).parent)
    (Path(__file__).parent / "store.json").write_text(
        json.dumps(
            store,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(print_dispatch(store))

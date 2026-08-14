from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from lsprotocol.types import (
    Diagnostic as LspDiagnostic,
)
from lsprotocol.types import (
    DiagnosticSeverity,
    DidChangeTextDocumentParams,
    DidOpenTextDocumentParams,
    DidSaveTextDocumentParams,
    Position,
    PublishDiagnosticsParams,
    Range,
)
from pygls.lsp.server import LanguageServer

from .linter import validate_text_helper
from typing import Literal
import tomllib
from importlib.metadata import version, PackageNotFoundError

try:
    VERSION = version("ymmsl-lsp")
except PackageNotFoundError:
    VERSION = "unknown"

server = LanguageServer("ymmsl-language-server", VERSION)


def uri_to_path(uri: str) -> Path:
    parsed = urlparse(uri)
    # Using url2pathname ensures Windows drive letters (e.g., file:///c:/...) decode cleanly
    return Path(url2pathname(parsed.path))


def to_lsp_severity(value: Literal["error", "warning", "info"]) -> DiagnosticSeverity:
    match value:
        case "error":
            return DiagnosticSeverity.Error
        case "warning":
            return DiagnosticSeverity.Warning
        case "info":
            return DiagnosticSeverity.Information


def publish_validation(
    ls: LanguageServer,
    uri: str,
) -> None:
    doc = ls.workspace.get_text_document(uri)
    path = uri_to_path(uri)

    results = validate_text_helper(doc.source, path)

    diagnostics: list[LspDiagnostic] = []

    for d in results:
        diagnostics.append(
            LspDiagnostic(
                range=Range(
                    start=Position(
                        line=max(0, d.line),
                        character=max(0, d.column),
                    ),
                    end=Position(
                        line=max(d.line, d.endLine),
                        character=max(
                            d.column + 1,
                            d.endColumn,
                        ),
                    ),
                ),
                message=d.message,
                severity=to_lsp_severity(d.severity),
                source="YMMSL",
            )
        )

    ls.text_document_publish_diagnostics(
        PublishDiagnosticsParams(
            uri=uri,
            diagnostics=diagnostics,
        )
    )


@server.feature("textDocument/didOpen")
def did_open(
    ls: LanguageServer,
    params: DidOpenTextDocumentParams,
) -> None:
    publish_validation(
        ls,
        params.text_document.uri,
    )


@server.feature("textDocument/didChange")
def did_change(
    ls: LanguageServer,
    params: DidChangeTextDocumentParams,
) -> None:
    publish_validation(
        ls,
        params.text_document.uri,
    )


@server.feature("textDocument/didSave")
def did_save(
    ls: LanguageServer,
    params: DidSaveTextDocumentParams,
) -> None:
    publish_validation(
        ls,
        params.text_document.uri,
    )

# yMMSL Language Server

Language Server Protocol (LSP) implementation for the yMMSL (YAML Muscle Modeling and Simulation Language) specification.

## Overview

This package provides language intelligence features (syntax checking, linting, diagnostics, and autocompletion) for yMMSL files. It is designed to be consumed by IDE extensions such as VS Code.

## Development Setup

To test or develop the server locally with `uv`:

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -e .
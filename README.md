# YMMSL Language Support

[Latest YMMSL Language Support Extension (.vsix)](
https://gitlab.eufus.psnc.pl/g2kgustaff/ymmsl_ls/-/jobs/artifacts/main/raw/ymmsl-language-support.vsix?job=build_vsix)

[VS Code installation tutorial](https a YMMSL Language Server Protocol (LSP) server built on top of the existing validation and consistency checks provided by https://github.com/multiscale/ymmsl-python.

The server enables IDEs and editors (e.g. VS Code, Emacs, and Neovim) to provide inline diagnostics and highlight validation errors directly in YMMSL files.

# Installation

## Linux executable

On Linux, you can download the latest prebuilt executable:

https://gitlab.eufus.psnc.pl/g2kgustaff/ymmsl_ls/-/jobs/artifacts/main/raw/artifacts/linux-x64/ymmsl-lsp?job=build:linux-x64

Place the executable under `bin/` in the repository root.

**Requirements**

- glibc >= 2.34

If you use the VS Code extension, the executable is already packaged and ready to use.

## Installing with pip

If you are not using the VS Code extension, you must install the server yourself:

```bash
pip install server
```

This installs the `ymmsl-lsp` executable into your virtual environment's `bin/` directory.

You must then expose its location through the `YMMSL_LSP_PATH` environment variable:

```bash
export YMMSL_LSP_PATH=/path/to/venv/bin/ymmsl-lsp
```

# How to Use

The LSP server is not very useful on its own and must be connected to an editor or IDE.

You can:

- Install the VS Code extension, or
- Generate configuration files for Emacs and Neovim.

To generate editor configurations:

```bash
python scripts/generate_editor_configs.py
```

Generated files will be written to:

```text
editors/generated/
```

## Visual Studio Code

Download the extension:

https://gitlab.eufus.psnc.pl/g2kgustaff/ymmsl_ls/-/jobs/artifacts/main/raw/ymmsl-language-support.vsix?job=build_vsix

Installation tutorial:

https://www.youtube.com/watch?v=nlHnlmtvjF4

The extension bundles the LSP server and should work out of the box.

## Emacs

The generated file `ymmsl-mode_emacs.el` provides YMMSL language support for Emacs.

### Quick test

Load the generated mode directly:

```bash
emacs -l editors/generated/ymmsl-mode_emacs.el
```

Alternatively, start Emacs and load the file manually:

```text
M-x load-file
```

and select:

```text
editors/generated/ymmsl-mode_emacs.el
```

### Permanent installation

Copy or symlink the file into your Emacs configuration and load it from your `init.el`:

```elisp
(add-to-list 'load-path "/path/to/editors/generated")
(load "ymmsl-mode_emacs")
```

Emacs package installation tutorial:

https://www.youtube.com/watch?v=at_fACZ_o9Q

## Neovim

The generated file `ymmsl-nvim.lua` provides YMMSL language support for Neovim.

### Quick test

Start Neovim and source the generated configuration:

```bash
nvim -c "source editors/generated/ymmsl-nvim.lua"
```

### Permanent installation

Install the plugin by copying it into Neovim's plugin directory:

```bash
mkdir -p ~/.config/nvim/plugin
cp editors/generated/ymmsl-nvim.lua ~/.config/nvim/plugin/
```

Alternatively, create a symbolic link:

```bash
mkdir -p ~/.config/nvim/plugin
ln -s $(pwd)/editors/generated/ymmsl-nvim.lua \
      ~/.config/nvim/plugin/ymmsl-nvim.lua
```

Neovim will automatically load the plugin on startup.

# What is `YMMSL_PATH`?

The Python validator resolves imported YMMSL modules using the `YMMSL_PATH` environment variable.

When a YMMSL file imports another module, the validator searches the directories listed in `YMMSL_PATH`. If an import cannot be resolved, ensure that `YMMSL_PATH` points to the directory (or directories) containing the required YMMSL modules.

Example:

```bash
export YMMSL_PATH=/path/to/ymmsl/modules
```

Multiple directories can be specified using a colon-separated list:

```bash
export YMMSL_PATH=/path/one:/path/two:/path/three
```

This works similarly to `PATH` and `PYTHONPATH`.
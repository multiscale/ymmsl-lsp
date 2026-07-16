[Latest YMMSL Language Support Extension (.vsix)](https://gitlab.eufus.psnc.pl/g2kgustaff/ymmsl_ls/-/jobs/artifacts/main/raw/ymmsl-language-support.vsix?job=build_vsix)

[Vscode installation tutorial](https://www.youtube.com/watch?v=nlHnlmtvjF4)

# YMMSL Extension

This extension adds language support for YMMSL, including:

- syntax highlighting via a TextMate grammar
- validation through an external Python validator
- quick fixes for missing semicolons
- YMMSL path configuration and troubleshooting support

## What is YMMSL_PATH?

The Python validator resolves imported YMMSL modules by reading the YMMSL_PATH environment variable. When imports fail, the validator needs a search path that points to the folder or folders containing those modules.

## Configuring YMMSL_PATH from VS Code

Use the command "YMMSL: Set YMMSL Path" to configure the search path without editing operating system environment variables.

You can store the value as either:

- a user setting, for use across your VS Code profile
- a workspace setting, for use only in the current workspace

The setting is exposed as:

```json
"ymmsl.path": "/path/to/ymmsl/modules"
```

## Inspecting the current value

Use "YMMSL: Show YMMSL Path" to see the current value in an information message and the Output panel.

Use "YMMSL: Show Environment Information" to inspect:

- the current YMMSL path
- whether validation is currently running
- the Python executable used by the validator
- the validator script location

## Revalidating documents

After changing the YMMSL path or fixing imports, run "YMMSL: Reload Validator" to revalidate all currently open YMMSL documents immediately.

## Troubleshooting

If imports fail, the extension will show diagnostics with hints to:

- verify the configured YMMSL path
- inspect the current path using "YMMSL: Show YMMSL Path"
- update the path using "YMMSL: Set YMMSL Path"

If no path is configured, a warning diagnostic is shown for YMMSL documents explaining that imports may fail until a path is set.

## Development

Run the following commands in this folder:

```bash
npm install
npm run compile
```

## Run in VS Code

1. Open this folder in VS Code.
2. Press F5 to launch the Extension Development Host.
3. Open a file with the `.ymmsl` extension.

## Package the extension

To create a VS Code package:

```bash
npx vsce package
```

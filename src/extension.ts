import * as fs from 'fs/promises';
import * as path from 'path';
import { spawn } from 'child_process';
import * as vscode from 'vscode';

// The language identifier and validator script path used by this extension.
const LANGUAGE_ID = 'ymmsl';
const VALIDATOR_SCRIPT = path.join(__dirname, '..', 'validator', 'validator.py');

let diagnosticCollection: vscode.DiagnosticCollection;
let outputChannel: vscode.OutputChannel;
let pythonExecutable = 'python';
let activeValidationCount = 0;

// Return true for YMMSL documents, including files that use the .ymmsl extension.
function isYmmslDocument(document: vscode.TextDocument): boolean {
    return document.languageId === LANGUAGE_ID || document.uri.fsPath.endsWith('.ymmsl');
}

function getWorkspaceRoot(): string | undefined {
    return vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
}

function getVenvPythonPath(workspaceRoot: string): string {
    return process.platform === 'win32'
        ? path.join(workspaceRoot, '.venv', 'Scripts', 'python.exe')
        : path.join(workspaceRoot, '.venv', 'bin', 'python');
}

function getConfiguredYmmslPath(): string {
    return (vscode.workspace.getConfiguration('ymmsl').get<string>('path') ?? '').trim();
}

function createMissingPathDiagnostic(): vscode.Diagnostic {
    const message = [
        'No YMMSL search path is configured.',
        'YMMSL imports may fail until a path is set.',
        'Run "YMMSL: Set YMMSL Path" to configure one.'
    ].join('\n');

    return new vscode.Diagnostic(
        new vscode.Range(0, 0, 0, 0),
        message,
        vscode.DiagnosticSeverity.Warning
    );
}

function revalidateOpenYmmslDocuments(): void {
    vscode.workspace.textDocuments.forEach((document) => {
        if (isYmmslDocument(document)) {
            void validateDocument(document);
        }
    });
}

async function runCommand(command: string, args: string[], cwd: string): Promise<void> {
    await new Promise<void>((resolve, reject) => {
        const child = spawn(command, args, { cwd, stdio: 'pipe' });
        let stderr = '';

        child.stderr.on('data', (chunk: Buffer) => {
            stderr += chunk.toString();
        });

        child.on('error', reject);
        child.on('close', (code: number | null) => {
            if (code === 0) {
                resolve();
            } else {
                reject(new Error(stderr.trim() || `Command failed: ${command} ${args.join(' ')}`));
            }
        });
    });
}

async function ensurePythonEnvironment(): Promise<string> {
    const workspaceRoot = getWorkspaceRoot();
    if (!workspaceRoot) {
        pythonExecutable = 'python';
        return pythonExecutable;
    }

    const venvRoot = path.join(workspaceRoot, '.venv');
    const venvPython = getVenvPythonPath(workspaceRoot);

    try {
        await fs.access(venvRoot);
    } catch {
        await runCommand('python', ['-m', 'venv', '.venv'], workspaceRoot);
    }

    try {
        await runCommand(venvPython, ['-c', 'import ymmsl'], workspaceRoot);
        pythonExecutable = venvPython;
        return pythonExecutable;
    } catch {
        try {
            await runCommand(venvPython, ['-m', 'pip', 'install', '--upgrade', 'pip', 'ymmsl'], workspaceRoot);
            pythonExecutable = venvPython;
            return pythonExecutable;
        } catch (error) {
            const detail = error instanceof Error ? error.message : String(error);
            pythonExecutable = venvPython;
            void vscode.window.showWarningMessage(
                `Unable to install ymmsl in the workspace virtual environment: ${detail}`
            );
            return pythonExecutable;
        }
    }
}

function severityFromString(value: string): vscode.DiagnosticSeverity {
    switch (value) {
        case 'warning':
            return vscode.DiagnosticSeverity.Warning;
        case 'info':
            return vscode.DiagnosticSeverity.Information;
        case 'error':
        default:
            return vscode.DiagnosticSeverity.Error;
    }
}

// Spawn the Python validator, parse its JSON diagnostics, and publish them to VS Code.
async function validateDocument(document: vscode.TextDocument): Promise<void> {
    if (!isYmmslDocument(document)) {
        diagnosticCollection.delete(document.uri);
        return;
    }

    const configuredPath = getConfiguredYmmslPath();
    const diagnostics: vscode.Diagnostic[] = [];

    if (!configuredPath) {
        diagnostics.push(createMissingPathDiagnostic());
    }

    const pythonExecutableForValidation = await ensurePythonEnvironment();
    const env = {
        ...process.env,
        YMMSL_PATH: configuredPath
    };

    activeValidationCount += 1;
    let settled = false;
    const completeValidation = () => {
        if (settled) {
            return;
        }

        settled = true;
        activeValidationCount = Math.max(0, activeValidationCount - 1);
    };

    const child = spawn(
        pythonExecutableForValidation,
        [VALIDATOR_SCRIPT, document.uri.fsPath],
        {
            cwd: path.join(__dirname, '..'),
            env
        }
    );

    let stdout = '';
    let stderr = '';

    child.stdout.on('data', (chunk: Buffer) => {
        stdout += chunk.toString();
    });

    child.stderr.on('data', (chunk: Buffer) => {
        stderr += chunk.toString();
    });

    child.on('error', () => {
        completeValidation();
        const launchDiagnostics = [...diagnostics];
        launchDiagnostics.push(
            new vscode.Diagnostic(
                new vscode.Range(0, 0, 0, 0),
                'Unable to launch Python validator. Ensure that python is available in PATH.',
                vscode.DiagnosticSeverity.Error
            )
        );

        diagnosticCollection.set(document.uri, launchDiagnostics);
    });

    child.on('close', (code: number | null) => {
        completeValidation();

        if (code !== 0) {
            const failureDiagnostics = [...diagnostics];

            if (stderr.trim()) {
                failureDiagnostics.push(
                    new vscode.Diagnostic(
                        new vscode.Range(0, 0, 0, 0),
                        `Validator failed: ${stderr.trim()}`,
                        vscode.DiagnosticSeverity.Error
                    )
                );
            }

            diagnosticCollection.set(document.uri, failureDiagnostics);
            return;
        }

        try {
            // Extract JSON from stdout in case the validator prints
            // logging information before or after the diagnostics.
            const jsonMatch = stdout.match(/(\[[\s\S]*\]|\{[\s\S]*\})/);

            if (!jsonMatch) {
                throw new Error('No JSON found in validator output.');
            }

            const payload = JSON.parse(jsonMatch[0]);

            const validatorDiagnostics: vscode.Diagnostic[] = [...diagnostics];

            const items = Array.isArray(payload)
                ? payload
                : [payload];

            for (const item of items) {
                if (!item || typeof item !== 'object') {
                    continue;
                }

                // YMMSL emits 0-based coordinates.
                // Also tolerate missing values.
                const line = Math.max(
                    0,
                    Number(item.line ?? 0)
                );

                const column = Math.max(
                    0,
                    Number(item.column ?? 0)
                );

                const severity = severityFromString(
                    String(item.severity ?? 'error')
                );

                const message = String(item.message ?? 'Validation issue');

                // Optional range support.
                const endLine = Math.max(
                    line,
                    Number(item.endLine ?? line)
                );

                const endColumn = Math.max(
                    column + 1,
                    Number(item.endColumn ?? (column + 1))
                );

                const start = new vscode.Position(
                    line,
                    column
                );

                const end = new vscode.Position(
                    endLine,
                    endColumn
                );

                validatorDiagnostics.push(
                    new vscode.Diagnostic(
                        new vscode.Range(start, end),
                        message,
                        severity
                    )
                );
            }

            diagnosticCollection.set(
                document.uri,
                validatorDiagnostics
            );

        } catch (error) {
            const message =
                error instanceof Error
                    ? error.message
                    : String(error);

            const parseDiagnostics = [...diagnostics];
            parseDiagnostics.push(
                new vscode.Diagnostic(
                    new vscode.Range(0, 0, 0, 1),
                    `Unable to parse validator output.\n\n${message}\n\nOutput:\n${stdout}`,
                    vscode.DiagnosticSeverity.Error
                )
            );

            diagnosticCollection.set(document.uri, parseDiagnostics);
        }
    });
}

export async function activate(context: vscode.ExtensionContext): Promise<void> {
    diagnosticCollection = vscode.languages.createDiagnosticCollection('ymmsl');
    outputChannel = vscode.window.createOutputChannel('YMMSL');

    context.subscriptions.push(diagnosticCollection, outputChannel);

    await ensurePythonEnvironment();

    const providers = [
        vscode.languages.registerCodeActionsProvider(
            LANGUAGE_ID,
            new YmmslCodeActionProvider()
        ),

        vscode.workspace.onDidOpenTextDocument((document) => {
            if (isYmmslDocument(document)) {
                void validateDocument(document);
            }
        }),

        vscode.workspace.onDidChangeTextDocument((event) => {
            if (isYmmslDocument(event.document)) {
                void validateDocument(event.document);
            }
        }),

        vscode.workspace.onDidSaveTextDocument((document) => {
            if (isYmmslDocument(document)) {
                void validateDocument(document);
            }
        }),

        vscode.workspace.onDidChangeConfiguration((event) => {
            if (event.affectsConfiguration('ymmsl.path')) {
                revalidateOpenYmmslDocuments();
            }
        })
    ];

    context.subscriptions.push(...providers);

    const commands = [
        vscode.commands.registerCommand('ymmsl.setPath', async () => {
            const currentValue = getConfiguredYmmslPath();
            const value = await vscode.window.showInputBox({
                prompt: 'Set YMMSL search path',
                value: currentValue,
                ignoreFocusOut: true,
                placeHolder: 'e.g. /path/to/ymmsl/modules'
            });

            if (value === undefined) {
                return;
            }

            const trimmedValue = value.trim();
            const target = vscode.workspace.workspaceFile || vscode.workspace.workspaceFolders?.length
                ? vscode.ConfigurationTarget.Workspace
                : vscode.ConfigurationTarget.Global;
            await vscode.workspace.getConfiguration('ymmsl').update('path', trimmedValue, target);

            outputChannel.appendLine(`[YMMSL] Updated YMMSL path to ${trimmedValue || '(empty)'}`);
            void vscode.window.showInformationMessage(
                trimmedValue
                    ? `YMMSL path updated to ${trimmedValue}.`
                    : 'YMMSL path cleared.'
            );
            revalidateOpenYmmslDocuments();
        }),

        vscode.commands.registerCommand('ymmsl.showPath', () => {
            const configuredPath = getConfiguredYmmslPath();
            const message = configuredPath
                ? `Current YMMSL path: ${configuredPath}`
                : 'No YMMSL path is configured.';

            outputChannel.appendLine(`[YMMSL] ${message}`);
            outputChannel.show(true);
            void vscode.window.showInformationMessage(message);
        }),

        vscode.commands.registerCommand('ymmsl.reloadValidator', () => {
            revalidateOpenYmmslDocuments();
            void vscode.window.showInformationMessage('YMMSL validation reloaded.');
        }),

        vscode.commands.registerCommand('ymmsl.showEnvironmentInfo', () => {
            const configuredPath = getConfiguredYmmslPath();
            const environmentInfo = [
                'YMMSL environment information',
                `- YMMSL path: ${configuredPath || '(not configured)'}`,
                `- Validator running: ${activeValidationCount > 0 ? 'yes' : 'no'}`,
                `- Python executable: ${pythonExecutable}`,
                `- Validator file: ${VALIDATOR_SCRIPT}`
            ].join('\n');

            outputChannel.appendLine(environmentInfo);
            outputChannel.show(true);
            void vscode.window.showInformationMessage('YMMSL environment information has been written to the Output panel.');
        })
    ];

    context.subscriptions.push(...commands);

    vscode.workspace.textDocuments.forEach((document) => {
        if (isYmmslDocument(document)) {
            void validateDocument(document);
        }
    });
}

export function deactivate(): void {
    // Cleanup is handled by the VS Code API lifecycle.
}

// Offer a quick fix that inserts the missing semicolon for validation errors.
class YmmslCodeActionProvider implements vscode.CodeActionProvider {
    public provideCodeActions(
        document: vscode.TextDocument,
        range: vscode.Range,
        context: vscode.CodeActionContext
    ): vscode.ProviderResult<vscode.CodeAction[]> {
        const actions: vscode.CodeAction[] = [];

        for (const diagnostic of context.diagnostics) {
            if (diagnostic.message.includes('Expected semicolon')) {
                const fix = new vscode.CodeAction(
                    'Insert semicolon',
                    vscode.CodeActionKind.QuickFix
                );

                fix.edit = new vscode.WorkspaceEdit();

                const insertPosition = new vscode.Position(
                    diagnostic.range.end.line,
                    diagnostic.range.end.character
                );

                fix.edit.insert(
                    document.uri,
                    insertPosition,
                    ';'
                );

                actions.push(fix);
            }
        }

        return actions;
    }
}
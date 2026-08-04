import * as path from 'path';
import * as vscode from 'vscode';

import { execFile } from 'child_process';
import {
    Executable,
    LanguageClient,
    LanguageClientOptions,
    ServerOptions,
    TransportKind
} from 'vscode-languageclient/node';

let client: LanguageClient | undefined;
let outputChannel: vscode.OutputChannel;

function getConfiguredYmmslPath(): string {
    return (vscode.workspace.getConfiguration('ymmsl').get<string>('path') ?? '').trim();
}

function getConfiguredPythonPath(): string {
    return (vscode.workspace.getConfiguration('ymmsl').get<string>('pythonPath') ?? '').trim();
}

/**
 * Creates fresh ServerOptions with current environment variables (YMMSL_PATH).
 */
function createServerOptions(launcherScript: string): ServerOptions {
    const currentYmmslPath = getConfiguredYmmslPath();
    outputChannel?.appendLine(`[YMMSL] Spawning LSP server with YMMSL_PATH="${currentYmmslPath}"`);

    const runExecutable: Executable = {
        command: launcherScript,
        args: [],
        transport: TransportKind.stdio,
        options: {
            env: {
                ...process.env,
                YMMSL_PATH: currentYmmslPath
            }
        }
    };

    return {
        run: runExecutable,
        debug: runExecutable
    };
}

/**
 * Stops any existing Language Client and launches a fresh instance with the updated environment.
 */
async function startOrRestartClient(context: vscode.ExtensionContext, launcherScript: string): Promise<void> {
    if (client) {
        outputChannel.appendLine('[YMMSL] Stopping existing Language Client...');
        try {
            await client.stop();
        } catch (error) {
            outputChannel.appendLine(`[YMMSL] Error stopping client: ${error}`);
        }
        client = undefined;
    }

    const serverOptions = createServerOptions(launcherScript);

    const clientOptions: LanguageClientOptions = {
        documentSelector: [{ scheme: 'file', language: 'ymmsl' }]
        // synchronize block omitted to prevent unhandled 'workspace/didChangeWatchedFiles' notifications
    };

    client = new LanguageClient(
        'ymmslLanguageServer',
        'YMMSL Language Server',
        serverOptions,
        clientOptions
    );

    outputChannel.appendLine('[YMMSL] Starting Language Client...');
    await client.start();
}

export async function activate(context: vscode.ExtensionContext): Promise<void> {
    // 1. Initialize Output Channel
    outputChannel = vscode.window.createOutputChannel('YMMSL');
    context.subscriptions.push(outputChannel);

    // 2. Resolve path to launcher script
    const launcherScript = context.asAbsolutePath(
        path.join('scripts', 'launch_language_server.py')
    );

    // 3. Initial Client Launch
    await startOrRestartClient(context, launcherScript);

    // 4. Register Extension Commands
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

            // Updating setting triggers onDidChangeConfiguration below
            await vscode.workspace.getConfiguration('ymmsl').update('path', trimmedValue, target);

            outputChannel.appendLine(`[YMMSL] Updated YMMSL path configuration to ${trimmedValue || '(empty)'}`);
            void vscode.window.showInformationMessage(
                trimmedValue
                    ? `YMMSL path updated to ${trimmedValue}.`
                    : 'YMMSL path cleared.'
            );
        }),

        vscode.commands.registerCommand('ymmsl.showPath', () => {
            const currentPath = getConfiguredYmmslPath();
            const message = currentPath
                ? `Current YMMSL path: ${currentPath}`
                : 'No YMMSL path is configured.';

            outputChannel.appendLine(`[YMMSL] ${message}`);
            outputChannel.show(true);
            void vscode.window.showInformationMessage(message);
        }),

        vscode.commands.registerCommand('ymmsl.reloadValidator', async () => {
            await startOrRestartClient(context, launcherScript);
            void vscode.window.showInformationMessage('YMMSL Language Server reloaded.');
        }),

        vscode.commands.registerCommand('ymmsl.showEnvironmentInfo', () => {
            const currentPath = getConfiguredYmmslPath();
            const pythonPath = getConfiguredPythonPath() || '(default system python)';

            const environmentInfo = [
                'YMMSL environment information',
                `- YMMSL path: ${currentPath || '(not configured)'}`,
                `- Configured Python path: ${pythonPath}`,
                `- Language Server running: ${client?.isRunning() ? 'yes' : 'no'}`,
                `- Launcher script: ${launcherScript}`
            ].join('\n');

            outputChannel.appendLine(environmentInfo);

            const scriptPath = path.join(context.extensionPath, 'scripts', 'info.sh');

            execFile('bash', [scriptPath], (error, stdout, stderr) => {
                outputChannel.appendLine('');
                outputChannel.appendLine('scripts/info.sh output');
                outputChannel.appendLine('----------------------');

                if (stdout.trim()) {
                    outputChannel.appendLine(stdout);
                }

                if (stderr.trim()) {
                    outputChannel.appendLine('stderr:');
                    outputChannel.appendLine(stderr);
                }

                if (error) {
                    outputChannel.appendLine(`script failed: ${error.message}`);
                }

                outputChannel.show(true);
            });

            void vscode.window.showInformationMessage(
                'YMMSL environment information written to Output panel.'
            );
        }),
        vscode.commands.registerCommand('ymmsl.changeYmmslVersion', async () => {
            const target = await vscode.window.showInputBox({
                prompt: 'Version (eg. 1.2.3, latest, or pyproject)'
            });

            if (target === undefined) {
                return; // cancelled
            }

            const checkbox = await vscode.window.showQuickPick(
                [
                    {
                        label: '$(check) Force install',
                        picked: false
                    }
                ],
                {
                    canPickMany: true,
                    title: 'Options'
                }
            );

            if (checkbox === undefined) {
                return;
            }

            const enableFeature = checkbox.length > 0;

            const scriptPath = path.join(context.extensionPath, 'scripts', 'manage_ymmsl.sh');
            const args = [
                scriptPath,
                target,
                ...(enableFeature ? ["--force"] : [])
            ];



            execFile("bash", args, async (error, stdout, stderr) => {
                if (!error) {
                    void vscode.window.showInformationMessage(
                        "New YMMSL version installed successfully."
                    );
                    await startOrRestartClient(context, launcherScript);
                    return;
                }

                outputChannel.appendLine("Installation failed.");

                if (stderr.trim()) {
                    outputChannel.appendLine(stderr);
                }

                if (stdout.trim()) {
                    outputChannel.appendLine(stdout);
                }

                outputChannel.show(true);

                void vscode.window.showErrorMessage(
                    "Failed to install new YMMSL version. See Output panel for details."
                );
            })
        })
    ];

    context.subscriptions.push(...commands);

    // 5. Watch Configuration Changes & Restart LSP Server
    context.subscriptions.push(
        vscode.workspace.onDidChangeConfiguration(async (event) => {
            if (event.affectsConfiguration('ymmsl.path') || event.affectsConfiguration('ymmsl.pythonPath')) {
                await startOrRestartClient(context, launcherScript);
            }
        })
    );
}

export async function deactivate(): Promise<void> {
    if (client) {
        await client.stop();
    }
}
import * as path from 'path';
import * as vscode from 'vscode';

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

function getConfiguredServerPath(): string {
    return (vscode.workspace.getConfiguration('ymmsl').get<string>('serverPath') ?? '').trim();
}

function createServerOptions(
    launcherScript: string,
    serverPath: string
): ServerOptions {
    const currentYmmslPath = getConfiguredYmmslPath();

    const launcherArgs: string[] = [];

    if (serverPath) {
        launcherArgs.push('--server-path', serverPath);
    }

    outputChannel.appendLine(
        `[YMMSL] Starting launcher ${launcherScript} ` +
        `(serverPath=${serverPath || '(none)'}, YMMSL_PATH=${currentYmmslPath || '(empty)'})`
    );

    const runExecutable: Executable = {
        command: launcherScript,
        args: launcherArgs,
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

async function startOrRestartClient(
    context: vscode.ExtensionContext,
    launcherScript: string,
    serverPath: string
): Promise<void> {
    if (client) {
        outputChannel.appendLine('[YMMSL] Stopping existing Language Client...');

        try {
            await client.stop();
        } catch (error) {
            outputChannel.appendLine(
                `[YMMSL] Error stopping client: ${String(error)}`
            );
        }

        client = undefined;
    }

    const serverOptions = createServerOptions(
        launcherScript,
        serverPath
    );

    const clientOptions: LanguageClientOptions = {
        documentSelector: [
            {
                scheme: 'file',
                language: 'ymmsl'
            }
        ]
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

export async function activate(
    context: vscode.ExtensionContext
): Promise<void> {
    outputChannel = vscode.window.createOutputChannel('YMMSL');
    context.subscriptions.push(outputChannel);

    const launcherScript = context.asAbsolutePath(
        path.join('scripts', 'launch_language_server.sh')
    );

    await startOrRestartClient(
        context,
        launcherScript,
        getConfiguredServerPath()
    );

    const commands = [
        vscode.commands.registerCommand(
            'ymmsl.setPath',
            async () => {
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

                const target =
                    vscode.workspace.workspaceFile ||
                        vscode.workspace.workspaceFolders?.length
                        ? vscode.ConfigurationTarget.Workspace
                        : vscode.ConfigurationTarget.Global;

                await vscode.workspace
                    .getConfiguration('ymmsl')
                    .update('path', trimmedValue, target);

                outputChannel.appendLine(
                    `[YMMSL] Updated YMMSL path configuration to ${trimmedValue || '(empty)'}`
                );

                void vscode.window.showInformationMessage(
                    trimmedValue
                        ? `YMMSL path updated to ${trimmedValue}.`
                        : 'YMMSL path cleared.'
                );
            }
        ),

        vscode.commands.registerCommand(
            'ymmsl.showPath',
            () => {
                const currentPath = getConfiguredYmmslPath();

                const message = currentPath
                    ? `Current YMMSL path: ${currentPath}`
                    : 'No YMMSL path is configured.';

                outputChannel.appendLine(`[YMMSL] ${message}`);
                outputChannel.show(true);

                void vscode.window.showInformationMessage(message);
            }
        ),

        vscode.commands.registerCommand(
            'ymmsl.reloadValidator',
            async () => {
                await startOrRestartClient(
                    context,
                    launcherScript,
                    getConfiguredServerPath()
                );

                void vscode.window.showInformationMessage(
                    'YMMSL Language Server reloaded.'
                );
            }
        ),

        vscode.commands.registerCommand(
            'ymmsl.showEnvironmentInfo',
            async () => {
                const currentPath = getConfiguredYmmslPath();
                const configuredServer =
                    getConfiguredServerPath() || '(not configured)';

                const environmentInfo = [
                    'YMMSL environment information',
                    `- YMMSL path: ${currentPath || '(not configured)'}`,
                    `- Configured server: ${configuredServer}`,
                    `- Launcher: ${launcherScript}`,
                    `- Language Server running: ${client ? 'yes' : 'no'}`
                ].join('\n');

                outputChannel.appendLine(environmentInfo);
                outputChannel.show(true);

                void vscode.window.showInformationMessage(
                    'YMMSL environment information written to Output panel.'
                );
            }
        ),

        vscode.commands.registerCommand(
            'ymmsl.changeYmmslVersion',
            async () => {
                void vscode.window.showInformationMessage(
                    'This extension uses the launcher to locate and start the language server. Configure "ymmsl.serverPath" to use a custom executable.'
                );
            }
        )
    ];

    context.subscriptions.push(...commands);

    context.subscriptions.push(
        vscode.workspace.onDidChangeConfiguration(
            async event => {
                if (
                    event.affectsConfiguration('ymmsl.path') ||
                    event.affectsConfiguration('ymmsl.serverPath')
                ) {
                    await startOrRestartClient(
                        context,
                        launcherScript,
                        getConfiguredServerPath()
                    );
                }
            }
        )
    );
}

export async function deactivate(): Promise<void> {
    if (client) {
        await client.stop();
    }
}
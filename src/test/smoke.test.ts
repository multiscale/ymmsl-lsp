import * as assert from 'assert';
import * as fs from 'fs';
import * as path from 'path';
import { spawnSync } from 'child_process';
import * as vscode from 'vscode';

suite('YMMSL Smoke Test', () => {

    test('creates venv and installs ymmsl', async function () {
        this.timeout(180000);

        const folders = vscode.workspace.workspaceFolders;

        assert.ok(
            folders && folders.length > 0,
            'No workspace folder opened'
        );

        const workspaceRoot = folders[0].uri.fsPath;

        const v01 = path.join(
            workspaceRoot,
            'test_v01.ymmsl'
        );

        const v02 = path.join(
            workspaceRoot,
            'test_v02.ymmsl'
        );

        fs.writeFileSync(
            v01,
            'ymmsl_version: v0.1\n'
        );

        fs.writeFileSync(
            v02,
            'ymmsl_version: v0.2\n'
        );

        const doc1 =
            await vscode.workspace.openTextDocument(v01);

        await vscode.window.showTextDocument(doc1);

        const doc2 =
            await vscode.workspace.openTextDocument(v02);

        await vscode.window.showTextDocument(doc2);

        const extension = vscode.extensions.all.find(
            e => e.packageJSON.name === 'ymmsl-language-support'
        );

        assert.ok(extension);

        await extension!.activate();

        const python =
            process.platform === 'win32'
                ? path.join(
                    workspaceRoot,
                    '.vscode',
                    'ymmsl_venv',
                    'Scripts',
                    'python.exe'
                )
                : path.join(
                    workspaceRoot,
                    '.vscode',
                    'ymmsl_venv',
                    'bin',
                    'python'
                );

        for (let i = 0; i < 90; i++) {
            if (fs.existsSync(python)) {
                break;
            }

            await new Promise(resolve =>
                setTimeout(resolve, 2000)
            );
        }

        assert.ok(
            fs.existsSync(python),
            'venv python not created'
        );
        const siteCheck = spawnSync(
            python,
            ['-m', 'pip', 'list'],
            { encoding: 'utf8' }
        );
        const pipList = spawnSync(
            python,
            ['-m', 'pip', 'list'],
            { encoding: 'utf8' }
        );
        assert.strictEqual(
            pipList.status,
            0,
            `pip unavailable\n${pipList.stderr}`
        );
        console.log('pip list:');
        console.log(pipList.stdout);
        console.log(pipList.stderr);

        console.log(siteCheck.stdout);
        const result = spawnSync(
            python,
            ['-c', 'import ymmsl'],
            { encoding: 'utf8' }
        );

        console.log('stdout:', result.stdout);
        console.log('stderr:', result.stderr);

        assert.strictEqual(
            result.status,
            0,
            `ymmsl package not installed\n${result.stderr}`
        );
    });
});
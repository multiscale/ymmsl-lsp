import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';
import { runTests } from '@vscode/test-electron';

async function main(): Promise<void> {

    const workspace = fs.mkdtempSync(
        path.join(os.tmpdir(), 'ymmsl-test-')
    );

    await runTests({
        extensionDevelopmentPath: path.resolve(__dirname, '../../..'),
        extensionTestsPath: path.resolve(__dirname, './suite/index'),
        launchArgs: [
            workspace,
            '--disable-gpu',
            '--disable-dev-shm-usage',
            '--no-sandbox'
        ]
    });
}

main().catch(err => {
    console.error(err);
    process.exit(1);
});
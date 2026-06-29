import { execFileSync } from 'child_process';
import path from 'path';
import { loadTestEnvironment } from './test-env';

function runCommand(command: string, args: string[]): void {
  execFileSync(command, args, {
    stdio: 'inherit',
    env: process.env,
  });
}

export async function resetTestDatabase(): Promise<void> {
  loadTestEnvironment();

  const command = process.platform === 'win32' ? 'npx.cmd' : 'npx';
  runCommand(command, ['prisma', 'db', 'push', '--force-reset', '--skip-generate']);
  runCommand(command, ['ts-node', path.resolve(process.cwd(), 'prisma/seed.ts')]);
}
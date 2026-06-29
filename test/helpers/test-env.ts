import fs from 'fs';
import path from 'path';

const DEFAULT_ENV: Record<string, string> = {
  NODE_ENV: 'test',
  PORT: '3101',
  DATABASE_URL: 'postgresql://postgres:postgres@localhost:5432/smartschool_test?schema=public',
  JWT_SECRET: 'smartschool-test-secret',
  JWT_EXPIRES_IN: '30m',
  FIELD_ENCRYPTION_KEY: 'smartschool-test-encryption-key',
  UPLOAD_DIR: './test/uploads',
};

function parseEnvFile(filePath: string): Record<string, string> {
  if (!fs.existsSync(filePath)) {
    return {};
  }

  const result: Record<string, string> = {};
  const fileContents = fs.readFileSync(filePath, 'utf8');

  for (const rawLine of fileContents.split(/\r?\n/)) {
    const line = rawLine.trim();

    if (!line || line.startsWith('#')) {
      continue;
    }

    const separatorIndex = line.indexOf('=');
    if (separatorIndex === -1) {
      continue;
    }

    const key = line.slice(0, separatorIndex).trim();
    const value = line.slice(separatorIndex + 1).trim();
    result[key] = value;
  }

  return result;
}

export function loadTestEnvironment(): Record<string, string> {
  const envFiles = [path.resolve(process.cwd(), '.env.test'), path.resolve(process.cwd(), '.env.test.example')];
  const loaded: Record<string, string> = {};

  for (const envFile of envFiles) {
    Object.assign(loaded, parseEnvFile(envFile));
  }

  for (const [key, defaultValue] of Object.entries(DEFAULT_ENV)) {
    process.env[key] ??= loaded[key] ?? defaultValue;
  }

  for (const [key, value] of Object.entries(loaded)) {
    process.env[key] ??= value;
  }

  const uploadDir = path.resolve(process.cwd(), process.env.UPLOAD_DIR ?? DEFAULT_ENV.UPLOAD_DIR);
  fs.mkdirSync(uploadDir, { recursive: true });

  return { ...DEFAULT_ENV, ...loaded };
}
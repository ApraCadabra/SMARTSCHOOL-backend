import { resetTestDatabase } from '../test/helpers/test-db';

void resetTestDatabase().catch((error: unknown) => {
  // eslint-disable-next-line no-console
  console.error(error);
  process.exitCode = 1;
});
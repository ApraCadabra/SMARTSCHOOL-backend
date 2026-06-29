# Testing

This repository ships with a dedicated E2E harness for the NestJS + Prisma API.

## Environment

The test bootstrap loads `.env.test` first, then `.env.test.example`, and finally a set of safe defaults. The important variables are:

- `DATABASE_URL`: test PostgreSQL database URL
- `JWT_SECRET`: signing key for auth tests
- `JWT_EXPIRES_IN`: token lifetime used by the auth module
- `FIELD_ENCRYPTION_KEY`: fallback key used by shared encryption helpers
- `UPLOAD_DIR`: scratch directory for upload-related tests

## Database reset

The test database reset flow uses Prisma schema push because this workspace does not carry a migration history.

```bash
npm run test:db:reset
```

That command resets the schema and seeds the admin user defined in `prisma/seed.ts`.

## E2E tests

Run the API tests with:

```bash
npm run test:e2e
```

Or use the helper script:

```bash
bash scripts/test-api.sh
```

The initial suite covers:

- health and readiness endpoints
- seeded admin login
- authenticated profile lookup
- logout
- invalid credential rejection

## Extending coverage

Add new specs under `test/e2e/` and reuse the helpers in `test/helpers/` for app bootstrapping, test DB resets, and authenticated requests.
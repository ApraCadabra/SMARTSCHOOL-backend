# SmartSchool Backend

NestJS + Prisma backend for the SmartSchool school management system.

## Stack

- NestJS
- TypeScript
- Prisma
- PostgreSQL
- JWT authentication
- RBAC guards and decorators

## Setup

1. Copy `.env.example` to `.env` and adjust the values.
2. Start dependencies:

```bash
docker compose up -d
```

3. Install packages:

```bash
npm install
```

4. Create the database schema:

```bash
npx prisma migrate dev --name init
```

5. Generate the client and seed initial data:

```bash
npx prisma generate
npm run seed
```

## Run

Development:

```bash
npm run start:dev
```

Production build:

```bash
npm run build
npm run start:prod
```

The compiled entrypoint is emitted to `dist/src/main.js`.

## Useful Commands

- `npm run prisma:studio`
- `npx prisma migrate dev`
- `npm run seed`
- `npm run lint`

## API Docs

Swagger is available at `/docs` when the application is running.

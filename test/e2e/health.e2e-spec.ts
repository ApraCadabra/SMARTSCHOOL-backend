import { INestApplication } from '@nestjs/common';
import request from 'supertest';
import { createTestApplication } from '../helpers/test-app';
import { resetTestDatabase } from '../helpers/test-db';

describe('Health endpoints', () => {
  let app: INestApplication;

  beforeAll(async () => {
    await resetTestDatabase();
    app = await createTestApplication();
  });

  afterAll(async () => {
    await app.close();
  });

  it('returns system health', async () => {
    await request(app.getHttpServer())
      .get('/api/v1/health')
      .expect(200)
      .expect({ status: 'ok', db: 'ok', cache: 'ok', version: '1.0.0' });
  });

  it('returns readiness health', async () => {
    await request(app.getHttpServer())
      .get('/api/v1/health/readiness')
      .expect(200)
      .expect({ status: 'ok', db: 'ok', cache: 'ok', version: '1.0.0' });
  });
});
import { INestApplication } from '@nestjs/common';
import request from 'supertest';
import { ADMIN_EMAIL } from '../fixtures/admin.fixture';
import { buildLoginDto } from '../factories/auth.factory';
import { createTestApplication } from '../helpers/test-app';
import { loginAsAdmin } from '../helpers/authenticated-client';
import { resetTestDatabase } from '../helpers/test-db';

describe('Auth endpoints', () => {
  let app: INestApplication;

  beforeAll(async () => {
    await resetTestDatabase();
    app = await createTestApplication();
  });

  afterAll(async () => {
    await app.close();
  });

  it('logs in the seeded admin user', async () => {
    const response = await request(app.getHttpServer())
      .post('/api/v1/auth/login')
      .send(buildLoginDto())
      .expect(201);

    expect(response.body).toMatchObject({
      accessToken: expect.any(String),
      expiresInSeconds: 1800,
      sessionId: expect.any(String),
      user: {
        email: ADMIN_EMAIL,
        role: 'ADMIN',
      },
    });
  });

  it('returns the active user profile', async () => {
    const { accessToken } = await loginAsAdmin(app);

    const response = await request(app.getHttpServer())
      .get('/api/v1/auth/me')
      .set('Authorization', `Bearer ${accessToken}`)
      .expect(200);

    expect(response.body).toMatchObject({
      user: {
        email: ADMIN_EMAIL,
        role: 'ADMIN',
      },
      permissions: ['ADMIN'],
    });
  });

  it('logs out the current session', async () => {
    const { accessToken } = await loginAsAdmin(app);

    await request(app.getHttpServer())
      .post('/api/v1/auth/logout')
      .set('Authorization', `Bearer ${accessToken}`)
      .expect(201)
      .expect({ message: 'Logged out' });
  });

  it('rejects invalid credentials', async () => {
    await request(app.getHttpServer())
      .post('/api/v1/auth/login')
      .send({ emailOrPhone: ADMIN_EMAIL, password: 'invalid-password' })
      .expect(401);
  });
});
import { INestApplication } from '@nestjs/common';
import request from 'supertest';
import { ADMIN_LOGIN } from '../fixtures/admin.fixture';

export async function loginAsAdmin(app: INestApplication) {
  const response = await request(app.getHttpServer())
    .post('/api/v1/auth/login')
    .send(ADMIN_LOGIN)
    .expect(201);

  return response.body as { accessToken: string; expiresInSeconds: number; sessionId: string };
}
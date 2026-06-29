import { ADMIN_LOGIN } from '../fixtures/admin.fixture';

export function buildLoginDto(overrides: Partial<typeof ADMIN_LOGIN> = {}): typeof ADMIN_LOGIN {
  return {
    ...ADMIN_LOGIN,
    ...overrides,
  };
}

export function buildChangePasswordDto(overrides: { currentPassword?: string; newPassword?: string } = {}) {
  return {
    currentPassword: 'P@ssw0rd!',
    newPassword: 'N3wP@ssw0rd!',
    ...overrides,
  };
}
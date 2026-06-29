export type PublicUserFixture = {
  user_id: string;
  email: string;
  role: string;
  name: string;
  phone_number: string | null;
};

export function buildPublicUserFixture(overrides: Partial<PublicUserFixture> = {}): PublicUserFixture {
  return {
    user_id: 'user-test-id',
    email: 'user@school.local',
    role: 'ADMIN',
    name: 'Test User',
    phone_number: null,
    ...overrides,
  };
}
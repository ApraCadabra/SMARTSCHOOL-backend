export enum RoleName {
  ADMIN = 'ADMIN',
  SECRETARY = 'SECRETARY',
  TEACHER = 'TEACHER',
  PARENT = 'PARENT',
}

export const roleDisplayNames: Record<RoleName, string> = {
  ADMIN: 'Admin',
  SECRETARY: 'Secretary',
  TEACHER: 'Teacher',
  PARENT: 'Parent',
};

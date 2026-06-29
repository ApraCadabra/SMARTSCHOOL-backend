import { PrismaClient, RoleName, UserStatus } from '@prisma/client';
import * as bcrypt from 'bcrypt';

const prisma = new PrismaClient();

async function main(): Promise<void> {
  const roleDescriptions: Record<RoleName, string> = {
    [RoleName.ADMIN]: 'System administrator',
    [RoleName.SECRETARY]: 'School secretary',
    [RoleName.TEACHER]: 'Teacher',
    [RoleName.PARENT]: 'Parent / guardian',
  };

  for (const roleName of Object.values(RoleName)) {
    await prisma.role.upsert({
      where: { name: roleName },
      update: { description: roleDescriptions[roleName] },
      create: { name: roleName, description: roleDescriptions[roleName] },
    });
  }

  const adminRole = await prisma.role.findUniqueOrThrow({ where: { name: RoleName.ADMIN } });
  const passwordHash = await bcrypt.hash('P@ssw0rd!', 12);

  await prisma.user.upsert({
    where: { email: 'admin@school.local' },
    update: { status: UserStatus.ACTIVE },
    create: {
      email: 'admin@school.local',
      name: 'System Admin',
      passwordHash,
      roleId: adminRole.id,
      status: UserStatus.ACTIVE,
    },
  });
}

main()
  .catch((error) => {
    // eslint-disable-next-line no-console
    console.error(error);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });

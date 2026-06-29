import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class RolesService {
  constructor(private readonly prisma: PrismaService) {}

  findByName(name: string) {
    return this.prisma.role.findUnique({ where: { name: name as never }, include: { permissions: { include: { permission: true } } } });
  }

  list() {
    return this.prisma.role.findMany({ include: { permissions: { include: { permission: true } } } });
  }
}

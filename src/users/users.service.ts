import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma, UserStatus } from '@prisma/client';
import * as bcrypt from 'bcrypt';
import { PrismaService } from '../prisma/prisma.service';
import { CreateUserDto } from './dto/create-user.dto';
import { UpdateUserDto } from './dto/update-user.dto';
import { RoleName } from '../common/constants/roles';

@Injectable()
export class UsersService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; search?: string; role?: RoleName }) {
    const where: Prisma.UserWhereInput = {
      deletedAt: null,
      ...(query.role ? { role: { name: query.role } } : {}),
      ...(query.search
        ? {
            OR: [
              { name: { contains: query.search, mode: 'insensitive' } },
              { email: { contains: query.search, mode: 'insensitive' } },
              { phoneNumber: { contains: query.search, mode: 'insensitive' } },
            ],
          }
        : {}),
    };

    const page = Math.max(1, query.page ?? 1);
    const pageSize = Math.min(100, Math.max(1, query.pageSize ?? 20));
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.user.count({ where }),
      this.prisma.user.findMany({
        where,
        include: { role: true },
        skip: (page - 1) * pageSize,
        take: pageSize,
        orderBy: { createdAt: 'desc' },
      }),
    ]);

    return {
      meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) },
      items: items.map((user) => this.toPublic(user)),
    };
  }

  async create(dto: CreateUserDto) {
    const existing = await this.prisma.user.findFirst({
      where: {
        OR: [{ email: dto.email }, ...(dto.phoneNumber ? [{ phoneNumber: dto.phoneNumber }] : [])],
      },
    });

    if (existing) {
      throw new ConflictException('Email or phone number already exists');
    }

    const role = await this.prisma.role.findUnique({ where: { name: dto.role } });
    if (!role) {
      throw new NotFoundException('Role not found');
    }

    const passwordHash = await bcrypt.hash(dto.password, 12);

    return this.prisma.$transaction(async (tx) => {
      const user = await tx.user.create({
        data: {
          email: dto.email,
          phoneNumber: dto.phoneNumber,
          name: dto.name,
          passwordHash,
          roleId: role.id,
          status: UserStatus.ACTIVE,
        },
        include: { role: true },
      });

      if (dto.role === 'TEACHER') {
        await tx.teacher.create({ data: { userId: user.id } });
      }

      if (dto.role === 'PARENT') {
        await tx.guardian.create({ data: { userId: user.id } });
      }

      return this.toPublic(user);
    });
  }

  async findOne(id: string) {
    const user = await this.prisma.user.findUnique({ where: { id }, include: { role: true } });
    if (!user || user.deletedAt) {
      throw new NotFoundException('User not found');
    }

    return this.toPublic(user);
  }

  async update(id: string, dto: UpdateUserDto) {
    const user = await this.prisma.user.findUnique({ where: { id }, include: { role: true } });
    if (!user || user.deletedAt) {
      throw new NotFoundException('User not found');
    }

    const roleId = dto.role
      ? (await this.prisma.role.findUniqueOrThrow({ where: { name: dto.role } })).id
      : undefined;

    if (dto.email || dto.phoneNumber) {
      const conflict = await this.prisma.user.findFirst({
        where: {
          id: { not: id },
          OR: [
            dto.email ? { email: dto.email } : undefined,
            dto.phoneNumber ? { phoneNumber: dto.phoneNumber } : undefined,
          ].filter(Boolean) as Prisma.UserWhereInput[],
        },
      });
      if (conflict) {
        throw new ConflictException('Email or phone number already exists');
      }
    }

    const updated = await this.prisma.user.update({
      where: { id },
      data: {
        email: dto.email,
        phoneNumber: dto.phoneNumber,
        name: dto.name,
        ...(roleId ? { roleId } : {}),
      },
      include: { role: true },
    });

    return this.toPublic(updated);
  }

  async disable(id: string): Promise<void> {
    const existing = await this.prisma.user.findUnique({ where: { id } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('User not found');
    }

    await this.prisma.user.update({ where: { id }, data: { status: UserStatus.DISABLED, deletedAt: new Date() } });
    await this.prisma.session.updateMany({ where: { userId: id }, data: { revokedAt: new Date() } });
  }

  private toPublic(user: { id: string; email: string; phoneNumber: string | null; name: string; role: { name: string } }) {
    return {
      user_id: user.id,
      email: user.email,
      phone_number: user.phoneNumber,
      name: user.name,
      role: user.role.name,
    };
  }
}

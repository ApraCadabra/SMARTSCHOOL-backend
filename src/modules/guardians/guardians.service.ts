import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateGuardianDto } from './dto/create-guardian.dto';
import { UpdateGuardianDto } from './dto/update-guardian.dto';

@Injectable()
export class GuardiansService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; search?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.GuardianWhereInput = {
      deletedAt: null,
      ...(query.search
        ? {
            OR: [
              { code: { contains: query.search, mode: 'insensitive' } },
              { user: { name: { contains: query.search, mode: 'insensitive' } } },
            ],
          }
        : {}),
    };

    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.guardian.count({ where }),
      this.prisma.guardian.findMany({ where, include: { user: true }, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);

    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((guardian) => this.toResponse(guardian)) };
  }

  async create(dto: CreateGuardianDto) {
    const user = await this.prisma.user.findUnique({ where: { id: dto.userId }, include: { role: true } });
    if (!user || user.deletedAt) {
      throw new NotFoundException('User not found');
    }
    if (user.role.name !== 'PARENT') {
      throw new ConflictException('User must have the Parent role');
    }
    const guardian = await this.prisma.guardian.create({ data: { userId: dto.userId, code: dto.code }, include: { user: true } });
    return this.toResponse(guardian);
  }

  async findOne(guardianId: string) {
    const guardian = await this.prisma.guardian.findUnique({ where: { id: guardianId }, include: { user: true } });
    if (!guardian || guardian.deletedAt) {
      throw new NotFoundException('Guardian not found');
    }
    return this.toResponse(guardian);
  }

  async update(guardianId: string, dto: UpdateGuardianDto) {
    const existing = await this.prisma.guardian.findUnique({ where: { id: guardianId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Guardian not found');
    }
    if (dto.userId) {
      const user = await this.prisma.user.findUnique({ where: { id: dto.userId }, include: { role: true } });
      if (!user || user.deletedAt || user.role.name !== 'PARENT') {
        throw new ConflictException('User must have the Parent role');
      }
    }
    const guardian = await this.prisma.guardian.update({ where: { id: guardianId }, data: { userId: dto.userId, code: dto.code }, include: { user: true } });
    return this.toResponse(guardian);
  }

  private toResponse(guardian: { id: string; userId: string; code: string | null; user?: { id: string; email: string; name: string } }) {
    return { guardian_id: guardian.id, user_id: guardian.userId, code: guardian.code, user: guardian.user };
  }
}

import { Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateGradeTypeDto } from './dto/create-grade-type.dto';
import { UpdateGradeTypeDto } from './dto/update-grade-type.dto';

@Injectable()
export class GradeTypesService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.GradeTypeWhereInput = { deletedAt: null };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.gradeType.count({ where }),
      this.prisma.gradeType.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  async create(dto: CreateGradeTypeDto) {
    const gradeType = await this.prisma.gradeType.create({ data: dto });
    return this.toResponse(gradeType);
  }

  async update(gradeTypeId: string, dto: UpdateGradeTypeDto) {
    const existing = await this.prisma.gradeType.findUnique({ where: { id: gradeTypeId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Grade type not found');
    const gradeType = await this.prisma.gradeType.update({ where: { id: gradeTypeId }, data: dto });
    return this.toResponse(gradeType);
  }

  private toResponse(item: { id: string; total: number; name: string }) {
    return { grades_t_id: item.id, total: item.total, name: item.name };
  }
}

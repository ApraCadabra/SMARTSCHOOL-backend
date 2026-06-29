import { Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateSubjectDto } from './dto/create-subject.dto';
import { UpdateSubjectDto } from './dto/update-subject.dto';

@Injectable()
export class SubjectsService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; year?: number; search?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.SubjectWhereInput = {
      deletedAt: null,
      ...(query.year ? { year: query.year } : {}),
      ...(query.search ? { name: { contains: query.search, mode: 'insensitive' } } : {}),
    };

    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.subject.count({ where }),
      this.prisma.subject.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);

    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((subject) => this.toResponse(subject)) };
  }

  async create(dto: CreateSubjectDto) {
    const subject = await this.prisma.subject.create({ data: { year: dto.year, name: dto.name, totalGrade: dto.totalGrade, numberOfSessions: dto.numberOfSessions } });
    return this.toResponse(subject);
  }

  async findOne(subjectId: string) {
    const subject = await this.prisma.subject.findUnique({ where: { id: subjectId } });
    if (!subject || subject.deletedAt) {
      throw new NotFoundException('Subject not found');
    }
    return this.toResponse(subject);
  }

  async update(subjectId: string, dto: UpdateSubjectDto) {
    const existing = await this.prisma.subject.findUnique({ where: { id: subjectId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Subject not found');
    }
    const subject = await this.prisma.subject.update({ where: { id: subjectId }, data: { year: dto.year, name: dto.name, totalGrade: dto.totalGrade, numberOfSessions: dto.numberOfSessions } });
    return this.toResponse(subject);
  }

  async delete(subjectId: string): Promise<void> {
    const existing = await this.prisma.subject.findUnique({ where: { id: subjectId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Subject not found');
    }
    await this.prisma.subject.update({ where: { id: subjectId }, data: { deletedAt: new Date() } });
  }

  private toResponse(subject: { id: string; year: number; name: string; totalGrade: number | null; numberOfSessions: number | null }) {
    return { subject_id: subject.id, year: subject.year, name: subject.name, total_grade: subject.totalGrade, number_of_sessions: subject.numberOfSessions };
  }
}

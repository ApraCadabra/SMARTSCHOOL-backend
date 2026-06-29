import { Injectable, NotFoundException, ForbiddenException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateHomeworkDto } from './dto/create-homework.dto';
import { UpdateHomeworkDto } from './dto/update-homework.dto';

@Injectable()
export class HomeworkService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; classSubjectId?: string; date?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.HomeworkWhereInput = {
      deletedAt: null,
      ...(query.classSubjectId ? { classSubjectId: query.classSubjectId } : {}),
      ...(query.date ? { date: new Date(query.date) } : {}),
    };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.homework.count({ where }),
      this.prisma.homework.findMany({ where, skip, take, orderBy: { date: 'desc' } }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  async create(dto: CreateHomeworkDto, actor?: { userId?: string; role?: string }) {
    await this.ensureOwnership(dto.classSubjectId, actor);
    const classSubject = await this.prisma.classSubject.findUnique({ where: { id: dto.classSubjectId } });
    if (!classSubject || classSubject.deletedAt) throw new NotFoundException('Class-subject assignment not found');
    const homework = await this.prisma.homework.create({ data: { classSubjectId: dto.classSubjectId, details: dto.details, date: new Date(dto.date) } });
    return this.toResponse(homework);
  }

  async findOne(homeworkId: string) {
    const homework = await this.prisma.homework.findUnique({ where: { id: homeworkId } });
    if (!homework || homework.deletedAt) throw new NotFoundException('Homework not found');
    return this.toResponse(homework);
  }

  async update(homeworkId: string, dto: UpdateHomeworkDto, actor?: { userId?: string; role?: string }) {
    const existing = await this.prisma.homework.findUnique({ where: { id: homeworkId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Homework not found');
    await this.ensureOwnership(existing.classSubjectId, actor);
    const homework = await this.prisma.homework.update({ where: { id: homeworkId }, data: { classSubjectId: dto.classSubjectId, details: dto.details, date: dto.date ? new Date(dto.date) : undefined } });
    return this.toResponse(homework);
  }

  async delete(homeworkId: string, actor?: { userId?: string; role?: string }): Promise<void> {
    const existing = await this.prisma.homework.findUnique({ where: { id: homeworkId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Homework not found');
    await this.ensureOwnership(existing.classSubjectId, actor);
    await this.prisma.homework.update({ where: { id: homeworkId }, data: { deletedAt: new Date() } });
  }

  private async ensureOwnership(classSubjectId: string, actor?: { userId?: string; role?: string }) {
    if (!actor?.userId || actor.role === 'ADMIN' || actor.role === 'SECRETARY') return;
    if (actor.role !== 'TEACHER') throw new ForbiddenException('Not allowed');
    const teacher = await this.prisma.teacher.findUnique({ where: { userId: actor.userId } });
    if (!teacher) throw new ForbiddenException('Teacher profile not found');
    const assignment = await this.prisma.classSubject.findUnique({ where: { id: classSubjectId } });
    if (!assignment || assignment.teacherId !== teacher.id) throw new ForbiddenException('Teacher does not own this assignment');
  }

  private toResponse(homework: { id: string; classSubjectId: string; details: string; date: Date }) {
    return { homework_id: homework.id, class_s_id: homework.classSubjectId, details: homework.details, date: homework.date };
  }
}

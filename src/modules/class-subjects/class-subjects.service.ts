import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateClassSubjectDto } from './dto/create-class-subject.dto';
import { UpdateClassSubjectDto } from './dto/update-class-subject.dto';

@Injectable()
export class ClassSubjectsService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; classId?: string; teacherId?: string; subjectId?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.ClassSubjectWhereInput = {
      deletedAt: null,
      ...(query.classId ? { classId: query.classId } : {}),
      ...(query.teacherId ? { teacherId: query.teacherId } : {}),
      ...(query.subjectId ? { subjectId: query.subjectId } : {}),
    };

    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.classSubject.count({ where }),
      this.prisma.classSubject.findMany({ where, skip, take, include: { class: true, subject: true, teacher: true } }),
    ]);

    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  async create(dto: CreateClassSubjectDto) {
    await this.ensureLinks(dto.classId, dto.subjectId, dto.teacherId);
    const existing = await this.prisma.classSubject.findFirst({ where: { classId: dto.classId, subjectId: dto.subjectId, deletedAt: null } });
    if (existing) {
      throw new ConflictException('Assignment already exists');
    }
    const assignment = await this.prisma.classSubject.create({ data: dto, include: { class: true, subject: true, teacher: true } });
    return this.toResponse(assignment);
  }

  async findOne(classSubjectId: string) {
    const assignment = await this.prisma.classSubject.findUnique({ where: { id: classSubjectId }, include: { class: true, subject: true, teacher: true } });
    if (!assignment || assignment.deletedAt) {
      throw new NotFoundException('Class-subject assignment not found');
    }
    return this.toResponse(assignment);
  }

  async update(classSubjectId: string, dto: UpdateClassSubjectDto) {
    const existing = await this.prisma.classSubject.findUnique({ where: { id: classSubjectId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Class-subject assignment not found');
    }
    const classId = dto.classId ?? existing.classId;
    const subjectId = dto.subjectId ?? existing.subjectId;
    const teacherId = dto.teacherId ?? existing.teacherId;
    await this.ensureLinks(classId, subjectId, teacherId);
    const duplicate = await this.prisma.classSubject.findFirst({ where: { classId, subjectId, deletedAt: null, id: { not: classSubjectId } } });
    if (duplicate) {
      throw new ConflictException('Assignment already exists');
    }
    const assignment = await this.prisma.classSubject.update({ where: { id: classSubjectId }, data: { classId, subjectId, teacherId }, include: { class: true, subject: true, teacher: true } });
    return this.toResponse(assignment);
  }

  async delete(classSubjectId: string): Promise<void> {
    const existing = await this.prisma.classSubject.findUnique({ where: { id: classSubjectId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Class-subject assignment not found');
    }
    await this.prisma.classSubject.update({ where: { id: classSubjectId }, data: { deletedAt: new Date() } });
  }

  private async ensureLinks(classId: string, subjectId: string, teacherId: string) {
    const [schoolClass, subject, teacher] = await Promise.all([
      this.prisma.class.findUnique({ where: { id: classId } }),
      this.prisma.subject.findUnique({ where: { id: subjectId } }),
      this.prisma.teacher.findUnique({ where: { id: teacherId } }),
    ]);
    if (!schoolClass || schoolClass.deletedAt) throw new NotFoundException('Class not found');
    if (!subject || subject.deletedAt) throw new NotFoundException('Subject not found');
    if (!teacher || teacher.deletedAt) throw new NotFoundException('Teacher not found');
  }

  private toResponse(item: { id: string; classId: string; subjectId: string; teacherId: string; class: { id: string }; subject: { id: string }; teacher: { id: string } }) {
    return { class_s_id: item.id, class_id: item.classId, subject_id: item.subjectId, teacher_id: item.teacherId };
  }
}

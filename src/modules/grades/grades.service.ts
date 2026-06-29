import { ConflictException, ForbiddenException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { JobsService } from '../jobs/jobs.service';
import { normalizePagination } from '../../common/utils/pagination';
import { BulkGradeDto } from './dto/bulk-grade.dto';
import { CreateGradeDto } from './dto/create-grade.dto';
import { UpdateGradeDto } from './dto/update-grade.dto';

@Injectable()
export class GradesService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jobsService: JobsService,
  ) {}

  async list(query: { page?: number; pageSize?: number; studentId?: string; classSubjectId?: string; gradeTypeId?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.GradeWhereInput = {
      deletedAt: null,
      ...(query.studentId ? { studentId: query.studentId } : {}),
      ...(query.classSubjectId ? { classSubjectId: query.classSubjectId } : {}),
      ...(query.gradeTypeId ? { gradeTypeId: query.gradeTypeId } : {}),
    };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.grade.count({ where }),
      this.prisma.grade.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  async create(dto: CreateGradeDto, actor?: { userId?: string; role?: string }) {
    await this.ensureRules(dto, actor);
    const gradeType = await this.prisma.gradeType.findUnique({ where: { id: dto.gradeTypeId } });
    if (!gradeType || gradeType.deletedAt) throw new NotFoundException('Grade type not found');
    if (dto.value > gradeType.total) throw new ConflictException('Grade value exceeds total');
    const grade = await this.prisma.grade.upsert({
      where: { studentId_classSubjectId_gradeTypeId: { studentId: dto.studentId, classSubjectId: dto.classSubjectId, gradeTypeId: dto.gradeTypeId } },
      update: { value: dto.value },
      create: { studentId: dto.studentId, classSubjectId: dto.classSubjectId, gradeTypeId: dto.gradeTypeId, value: dto.value },
    });
    return this.toResponse(grade);
  }

  async update(gradeId: string, dto: UpdateGradeDto, actor?: { userId?: string; role?: string }) {
    const existing = await this.prisma.grade.findUnique({ where: { id: gradeId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Grade not found');
    await this.ensureRules({ studentId: dto.studentId ?? existing.studentId, classSubjectId: dto.classSubjectId ?? existing.classSubjectId, gradeTypeId: dto.gradeTypeId ?? existing.gradeTypeId, value: dto.value ?? existing.value }, actor);
    const gradeType = await this.prisma.gradeType.findUnique({ where: { id: dto.gradeTypeId ?? existing.gradeTypeId } });
    if (!gradeType || gradeType.deletedAt) throw new NotFoundException('Grade type not found');
    if ((dto.value ?? existing.value) > gradeType.total) throw new ConflictException('Grade value exceeds total');
    const grade = await this.prisma.grade.update({ where: { id: gradeId }, data: { studentId: dto.studentId, classSubjectId: dto.classSubjectId, gradeTypeId: dto.gradeTypeId, value: dto.value } });
    return this.toResponse(grade);
  }

  async delete(gradeId: string): Promise<void> {
    const existing = await this.prisma.grade.findUnique({ where: { id: gradeId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Grade not found');
    await this.prisma.grade.delete({ where: { id: gradeId } });
  }

  async bulk(dto: BulkGradeDto, actor?: { userId?: string; role?: string }) {
    const job = await this.jobsService.create('grades.bulk', dto);
    void this.jobsService.run(job.id, async () => {
      const processed: Array<{ grade_id: string }> = [];
      for (const row of dto.rows) {
        const created = await this.create(row, actor);
        processed.push({ grade_id: created.grades_id });
      }
      return { processed: processed.length };
    });
    return { job_id: job.id, status: 'queued' };
  }

  private async ensureRules(dto: CreateGradeDto, actor?: { userId?: string; role?: string }) {
    const student = await this.prisma.student.findUnique({ where: { id: dto.studentId } });
    const classSubject = await this.prisma.classSubject.findUnique({ where: { id: dto.classSubjectId } });
    if (!student || student.deletedAt) throw new NotFoundException('Student not found');
    if (!classSubject || classSubject.deletedAt) throw new NotFoundException('Class-subject assignment not found');
    if (student.classId !== classSubject.classId) throw new ConflictException('Student is not enrolled in the class-subject class');

    if (actor?.role === 'ADMIN' || actor?.role === 'SECRETARY') return;
    if (actor?.role !== 'TEACHER') throw new ForbiddenException('Not allowed');
    const teacher = await this.prisma.teacher.findUnique({ where: { userId: actor.userId } });
    if (!teacher || teacher.id !== classSubject.teacherId) throw new ForbiddenException('Teacher does not own this class-subject');
  }

  private toResponse(grade: { id: string; studentId: string; classSubjectId: string; gradeTypeId: string; value: number }) {
    return { grades_id: grade.id, student_id: grade.studentId, class_s_id: grade.classSubjectId, grades_t_id: grade.gradeTypeId, value: grade.value };
  }
}

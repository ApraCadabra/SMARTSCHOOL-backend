import { Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateClassDto } from './dto/create-class.dto';
import { UpdateClassDto } from './dto/update-class.dto';

@Injectable()
export class ClassesService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; year?: number }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.ClassWhereInput = {
      deletedAt: null,
      ...(query.year ? { year: query.year } : {}),
    };

    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.class.count({ where }),
      this.prisma.class.findMany({ where, include: { supervisor: { include: { user: true } } }, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);

    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((entry) => this.toResponse(entry)) };
  }

  async create(dto: CreateClassDto) {
    if (dto.supervisorId) {
      const supervisor = await this.prisma.teacher.findUnique({ where: { id: dto.supervisorId } });
      if (!supervisor || supervisor.deletedAt) {
        throw new NotFoundException('Supervisor not found');
      }
    }

    const schoolClass = await this.prisma.class.create({ data: { year: dto.year, supervisorId: dto.supervisorId ?? null }, include: { supervisor: { include: { user: true } } } });
    return this.toResponse(schoolClass);
  }

  async findOne(classId: string) {
    const schoolClass = await this.prisma.class.findUnique({ where: { id: classId }, include: { supervisor: { include: { user: true } } } });
    if (!schoolClass || schoolClass.deletedAt) {
      throw new NotFoundException('Class not found');
    }
    return this.toResponse(schoolClass);
  }

  async update(classId: string, dto: UpdateClassDto) {
    const existing = await this.prisma.class.findUnique({ where: { id: classId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Class not found');
    }
    if (dto.supervisorId) {
      const supervisor = await this.prisma.teacher.findUnique({ where: { id: dto.supervisorId } });
      if (!supervisor || supervisor.deletedAt) {
        throw new NotFoundException('Supervisor not found');
      }
    }
    const schoolClass = await this.prisma.class.update({ where: { id: classId }, data: { year: dto.year, supervisorId: dto.supervisorId }, include: { supervisor: { include: { user: true } } } });
    return this.toResponse(schoolClass);
  }

  async delete(classId: string): Promise<void> {
    const existing = await this.prisma.class.findUnique({ where: { id: classId }, include: { students: true } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Class not found');
    }
    if (existing.students.length > 0) {
      throw new NotFoundException('Cannot delete class with students');
    }
    await this.prisma.class.update({ where: { id: classId }, data: { deletedAt: new Date() } });
  }

  async listStudents(classId: string) {
    const schoolClass = await this.prisma.class.findUnique({ where: { id: classId } });
    if (!schoolClass || schoolClass.deletedAt) {
      throw new NotFoundException('Class not found');
    }
    const students = await this.prisma.student.findMany({ where: { classId, deletedAt: null } });
    return students.map((student) => ({ student_id: student.id, guardian_id: student.guardianId, class_id: student.classId, name: student.name, Address: null }));
  }

  private toResponse(entry: { id: string; year: number; supervisorId: string | null; supervisor: { id: string; user?: { name: string } } | null }) {
    return { class_id: entry.id, year: entry.year, supervisor_id: entry.supervisorId };
  }
}

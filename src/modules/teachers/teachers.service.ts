import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma, DayOfWeek } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateTeacherDto } from './dto/create-teacher.dto';
import { UpdateTeacherDto } from './dto/update-teacher.dto';
import { UpsertAvailabilityDto } from './dto/upsert-availability.dto';

@Injectable()
export class TeachersService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; search?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.TeacherWhereInput = {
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
      this.prisma.teacher.count({ where }),
      this.prisma.teacher.findMany({ where, include: { user: true }, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);

    return {
      meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) },
      items: items.map((teacher) => this.toResponse(teacher)),
    };
  }

  async create(dto: CreateTeacherDto) {
    const user = await this.prisma.user.findUnique({ where: { id: dto.userId }, include: { role: true } });
    if (!user || user.deletedAt) {
      throw new NotFoundException('User not found');
    }
    if (user.role.name !== 'TEACHER') {
      throw new ConflictException('User must have the Teacher role');
    }

    const teacher = await this.prisma.teacher.create({ data: { userId: dto.userId, code: dto.code }, include: { user: true } });
    return this.toResponse(teacher);
  }

  async findOne(teacherId: string) {
    const teacher = await this.prisma.teacher.findUnique({ where: { id: teacherId }, include: { user: true } });
    if (!teacher || teacher.deletedAt) {
      throw new NotFoundException('Teacher not found');
    }
    return this.toResponse(teacher);
  }

  async update(teacherId: string, dto: UpdateTeacherDto) {
    const existing = await this.prisma.teacher.findUnique({ where: { id: teacherId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Teacher not found');
    }
    if (dto.userId) {
      const user = await this.prisma.user.findUnique({ where: { id: dto.userId }, include: { role: true } });
      if (!user || user.deletedAt || user.role.name !== 'TEACHER') {
        throw new ConflictException('User must have the Teacher role');
      }
    }
    const teacher = await this.prisma.teacher.update({ where: { id: teacherId }, data: { userId: dto.userId, code: dto.code }, include: { user: true } });
    return this.toResponse(teacher);
  }

  async archive(teacherId: string): Promise<void> {
    const existing = await this.prisma.teacher.findUnique({ where: { id: teacherId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Teacher not found');
    }
    await this.prisma.teacher.update({ where: { id: teacherId }, data: { deletedAt: new Date() } });
  }

  async listAvailability(teacherId: string) {
    const teacher = await this.prisma.teacher.findUnique({ where: { id: teacherId } });
    if (!teacher || teacher.deletedAt) {
      throw new NotFoundException('Teacher not found');
    }
    const slots = await this.prisma.teacherAvailability.findMany({ where: { teacherId }, orderBy: [{ day: 'asc' }, { session: 'asc' }] });
    return slots.map((slot) => ({ teacher_availibilty_id: slot.id, teacher_id: slot.teacherId, day: slot.day, session: slot.session }));
  }

  async replaceAvailability(teacherId: string, slots: UpsertAvailabilityDto[]) {
    const teacher = await this.prisma.teacher.findUnique({ where: { id: teacherId } });
    if (!teacher || teacher.deletedAt) {
      throw new NotFoundException('Teacher not found');
    }

    const unique = new Set<string>();
    for (const slot of slots) {
      const key = `${slot.day}:${slot.session}`;
      if (unique.has(key)) {
        throw new ConflictException('Duplicate day/session slot');
      }
      unique.add(key);
    }

    await this.prisma.teacherAvailability.deleteMany({ where: { teacherId } });
    await this.prisma.teacherAvailability.createMany({
      data: slots.map((slot) => ({ teacherId, day: slot.day as DayOfWeek, session: slot.session })),
    });

    return this.listAvailability(teacherId);
  }

  private toResponse(teacher: { id: string; userId: string; code: string | null; user?: { id: string; email: string; name: string } }) {
    return {
      teacher_id: teacher.id,
      user_id: teacher.userId,
      code: teacher.code,
      user: teacher.user,
    };
  }
}

import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma, DayOfWeek } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { CreateTimetableDto } from './dto/create-timetable.dto';
import { UpdateTimetableDto } from './dto/update-timetable.dto';

@Injectable()
export class TimetableService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; classId?: string; day?: string; session?: number }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.TimetableWhereInput = {
      deletedAt: null,
      ...(query.classId ? { classId: query.classId } : {}),
      ...(query.day ? { day: query.day as DayOfWeek } : {}),
      ...(query.session ? { session: query.session } : {}),
    };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.timetable.count({ where }),
      this.prisma.timetable.findMany({ where, skip, take, include: { classSubject: true }, orderBy: [{ day: 'asc' }, { session: 'asc' }] }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  async create(dto: CreateTimetableDto) {
    const classSubject = await this.prisma.classSubject.findUnique({ where: { id: dto.classSubjectId }, include: { teacher: true } });
    if (!classSubject || classSubject.deletedAt) throw new NotFoundException('Class-subject assignment not found');
    await this.ensureAvailability(classSubject.teacherId, dto.day, dto.session);
    await this.ensureConflicts(classSubject.classId, classSubject.teacherId, dto.day, dto.session);
    const timetable = await this.prisma.timetable.create({ data: { classSubjectId: dto.classSubjectId, classId: classSubject.classId, teacherId: classSubject.teacherId, day: dto.day as DayOfWeek, session: dto.session }, include: { classSubject: true } });
    return this.toResponse(timetable);
  }

  async findOne(timetableId: string) {
    const timetable = await this.prisma.timetable.findUnique({ where: { id: timetableId }, include: { classSubject: true } });
    if (!timetable || timetable.deletedAt) throw new NotFoundException('Timetable entry not found');
    return this.toResponse(timetable);
  }

  async update(timetableId: string, dto: UpdateTimetableDto) {
    const existing = await this.prisma.timetable.findUnique({ where: { id: timetableId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Timetable entry not found');
    const classSubjectId = dto.classSubjectId ?? existing.classSubjectId;
    const day = (dto.day ?? existing.day) as DayOfWeek;
    const session = dto.session ?? existing.session;
    const classSubject = await this.prisma.classSubject.findUnique({ where: { id: classSubjectId } });
    if (!classSubject || classSubject.deletedAt) throw new NotFoundException('Class-subject assignment not found');
    await this.ensureAvailability(classSubject.teacherId, day, session);
    await this.ensureConflicts(classSubject.classId, classSubject.teacherId, day, session, timetableId);
    const timetable = await this.prisma.timetable.update({ where: { id: timetableId }, data: { classSubjectId, classId: classSubject.classId, teacherId: classSubject.teacherId, day, session }, include: { classSubject: true } });
    return this.toResponse(timetable);
  }

  async delete(timetableId: string): Promise<void> {
    const existing = await this.prisma.timetable.findUnique({ where: { id: timetableId } });
    if (!existing || existing.deletedAt) throw new NotFoundException('Timetable entry not found');
    await this.prisma.timetable.update({ where: { id: timetableId }, data: { deletedAt: new Date() } });
  }

  private async ensureAvailability(teacherId: string, day: DayOfWeek, session: number) {
    const availability = await this.prisma.teacherAvailability.findFirst({ where: { teacherId, day, session, deletedAt: null } });
    if (!availability) throw new ConflictException('Teacher is not available for the requested slot');
  }

  private async ensureConflicts(classId: string, teacherId: string, day: DayOfWeek, session: number, excludeTimetableId?: string) {
    const conflict = await this.prisma.timetable.findFirst({
      where: {
        deletedAt: null,
        ...(excludeTimetableId ? { id: { not: excludeTimetableId } } : {}),
        OR: [{ classId, day, session }, { teacherId, day, session }],
      },
    });
    if (conflict) throw new ConflictException('Timetable conflict detected');
  }

  private toResponse(item: { id: string; classSubjectId: string; classId: string; teacherId: string; day: DayOfWeek; session: number }) {
    return { timetable_id: item.id, class_s_id: item.classSubjectId, day: item.day, session: item.session };
  }
}

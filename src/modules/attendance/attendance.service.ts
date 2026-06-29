import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { DayOfWeek, Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { JobsService } from '../jobs/jobs.service';
import { BulkAttendanceDto } from './dto/bulk-attendance.dto';

@Injectable()
export class AttendanceService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jobsService: JobsService,
  ) {}

  async bulk(dto: BulkAttendanceDto, actor?: { userId?: string; role?: string }) {
    const classEntity = await this.prisma.class.findUnique({ where: { id: dto.classId } });
    if (!classEntity || classEntity.deletedAt) {
      throw new NotFoundException('Class not found');
    }

    await this.ensureTeacherAccess(dto.classId, actor);

    const job = await this.jobsService.create('attendance.bulk', dto);
    void this.jobsService.run(job.id, async () => {
      for (const row of dto.rows) {
        const student = await this.prisma.student.findUnique({ where: { id: row.studentId } });
        if (!student || student.deletedAt || student.classId !== dto.classId) {
          throw new NotFoundException(`Student not found: ${row.studentId}`);
        }

        const existing = await this.prisma.attendance.findUnique({
          where: {
            studentId_day_session: {
              studentId: row.studentId,
              day: dto.day as DayOfWeek,
              session: dto.session,
            },
          },
        });

        if (existing && !dto.overrideExisting) {
          throw new ConflictException('Attendance row already exists');
        }

        await this.prisma.attendance.upsert({
          where: {
            studentId_day_session: {
              studentId: row.studentId,
              day: dto.day as DayOfWeek,
              session: dto.session,
            },
          },
          update: {
            classId: dto.classId,
            present: row.present,
            excuse: row.excuse,
          },
          create: {
            classId: dto.classId,
            studentId: row.studentId,
            day: dto.day as DayOfWeek,
            session: dto.session,
            present: row.present,
            excuse: row.excuse,
          },
        });
      }
      return { rows: dto.rows.length };
    });

    return { job_id: job.id, status: 'queued' };
  }

  private async ensureTeacherAccess(classId: string, actor?: { userId?: string; role?: string }) {
    if (actor?.role === 'ADMIN' || actor?.role === 'SECRETARY' || !actor?.userId) {
      return;
    }

    if (actor.role !== 'TEACHER') {
      throw new ConflictException('Not allowed');
    }

    const teacher = await this.prisma.teacher.findUnique({ where: { userId: actor.userId } });
    if (!teacher) {
      throw new NotFoundException('Teacher profile not found');
    }

    const ownedAssignment = await this.prisma.classSubject.findFirst({ where: { classId, teacherId: teacher.id, deletedAt: null } });
    if (!ownedAssignment) {
      throw new ConflictException('Teacher must be assigned to the class');
    }
  }
}

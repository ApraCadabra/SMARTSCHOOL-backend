import { ConflictException, Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { CreateAbsenceDto } from './dto/create-absence.dto';
import { CreateStudentDto } from './dto/create-student.dto';
import { UpdateStudentDto } from './dto/update-student.dto';
import { encryptText } from '../../common/utils/encryption';
import { normalizePagination } from '../../common/utils/pagination';

@Injectable()
export class StudentsService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: { page?: number; pageSize?: number; search?: string; classId?: string; guardianId?: string }, actor?: { userId?: string; role?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const guardianId = await this.resolveGuardianScope(query.guardianId, actor);
    const where: Prisma.StudentWhereInput = {
      deletedAt: null,
      ...(query.classId ? { classId: query.classId } : {}),
      ...(guardianId ? { guardianId } : {}),
      ...(query.search
        ? {
            name: { contains: query.search, mode: 'insensitive' },
          }
        : {}),
    };

    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.student.count({ where }),
      this.prisma.student.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);

    return {
      meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) },
      items: items.map((student) => this.toResponse(student)),
    };
  }

  async create(dto: CreateStudentDto) {
    const guardian = await this.prisma.guardian.findUnique({ where: { id: dto.guardianId } });
    const schoolClass = await this.prisma.class.findUnique({ where: { id: dto.classId } });
    if (!guardian || guardian.deletedAt) {
      throw new NotFoundException('Guardian not found');
    }
    if (!schoolClass || schoolClass.deletedAt) {
      throw new NotFoundException('Class not found');
    }

    const encrypted = dto.address ? encryptText(dto.address) : undefined;
    const student = await this.prisma.student.create({
      data: {
        guardianId: dto.guardianId,
        classId: dto.classId,
        name: dto.name,
        addressEncrypted: encrypted ? JSON.stringify({ encrypted: encrypted.encrypted, tag: encrypted.tag }) : null,
        addressIv: encrypted?.iv ?? null,
      },
    });

    return this.toResponse(student);
  }

  async findOne(studentId: string, actor?: { userId?: string; role?: string }) {
    const student = await this.prisma.student.findUnique({ where: { id: studentId } });
    if (!student || student.deletedAt) {
      throw new NotFoundException('Student not found');
    }

    await this.assertParentAccess(student.guardianId, actor);

    return this.toResponse(student);
  }

  async update(studentId: string, dto: UpdateStudentDto) {
    const existing = await this.prisma.student.findUnique({ where: { id: studentId } });
    if (!existing || existing.deletedAt) {
      throw new NotFoundException('Student not found');
    }

    if (dto.guardianId) {
      const guardian = await this.prisma.guardian.findUnique({ where: { id: dto.guardianId } });
      if (!guardian || guardian.deletedAt) {
        throw new NotFoundException('Guardian not found');
      }
    }

    if (dto.classId) {
      const schoolClass = await this.prisma.class.findUnique({ where: { id: dto.classId } });
      if (!schoolClass || schoolClass.deletedAt) {
        throw new NotFoundException('Class not found');
      }
    }

    const encrypted = dto.address ? encryptText(dto.address) : undefined;
    const student = await this.prisma.student.update({
      where: { id: studentId },
      data: {
        guardianId: dto.guardianId,
        classId: dto.classId,
        name: dto.name,
        ...(dto.address ? { addressEncrypted: JSON.stringify({ encrypted: encrypted?.encrypted, tag: encrypted?.tag }), addressIv: encrypted?.iv } : {}),
      },
    });

    return this.toResponse(student);
  }

  async archive(studentId: string): Promise<void> {
    const student = await this.prisma.student.findUnique({ where: { id: studentId } });
    if (!student || student.deletedAt) {
      throw new NotFoundException('Student not found');
    }

    await this.prisma.student.update({ where: { id: studentId }, data: { deletedAt: new Date() } });
  }

  async listAbsences(studentId: string, actor?: { userId?: string; role?: string }) {
    const student = await this.prisma.student.findUnique({ where: { id: studentId } });
    if (!student || student.deletedAt) {
      throw new NotFoundException('Student not found');
    }

    await this.assertParentAccess(student.guardianId, actor);

    const absences = await this.prisma.absence.findMany({ where: { studentId }, orderBy: { date: 'desc' } });
    return absences.map((absence) => ({
      absence_id: absence.id,
      student_id: absence.studentId,
      date: absence.date,
      excuse: absence.excuse,
    }));
  }

  async createAbsence(studentId: string, dto: CreateAbsenceDto) {
    const student = await this.prisma.student.findUnique({ where: { id: studentId } });
    if (!student || student.deletedAt) {
      throw new NotFoundException('Student not found');
    }

    try {
      const absence = await this.prisma.absence.create({
        data: {
          studentId,
          date: new Date(dto.date),
          excuse: dto.excuse,
        },
      });

      return {
        absence_id: absence.id,
        student_id: absence.studentId,
        date: absence.date,
        excuse: absence.excuse,
      };
    } catch {
      throw new ConflictException('An absence already exists for that date');
    }
  }

  private toResponse(student: { id: string; guardianId: string; classId: string; name: string; addressEncrypted: string | null; addressIv: string | null }) {
    let address: string | undefined;
    if (student.addressEncrypted && student.addressIv) {
      try {
        const payload = JSON.parse(student.addressEncrypted) as { encrypted: string; tag: string };
        address = payload.encrypted;
      } catch {
        address = undefined;
      }
    }

    return {
      student_id: student.id,
      guardian_id: student.guardianId,
      class_id: student.classId,
      name: student.name,
      Address: address,
    };
  }

  private async resolveGuardianScope(requestedGuardianId: string | undefined, actor?: { userId?: string; role?: string }) {
    if (actor?.role !== 'PARENT') {
      return requestedGuardianId;
    }

    const guardian = await this.prisma.guardian.findUnique({ where: { userId: actor.userId } });
    if (!guardian || guardian.deletedAt) {
      throw new NotFoundException('Guardian profile not found');
    }

    return guardian.id;
  }

  private async assertParentAccess(guardianId: string, actor?: { userId?: string; role?: string }) {
    if (actor?.role !== 'PARENT') {
      return;
    }

    const guardian = await this.prisma.guardian.findUnique({ where: { userId: actor.userId } });
    if (!guardian || guardian.deletedAt || guardian.id !== guardianId) {
      throw new NotFoundException('Student not found');
    }
  }
}

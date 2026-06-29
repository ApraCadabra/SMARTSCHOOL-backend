import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../prisma/prisma.service';

@Injectable()
export class DashboardService {
  constructor(private readonly prisma: PrismaService) {}

  async summary() {
    const [students, teachers, classes, pendingHomework, absencesToday] = await Promise.all([
      this.prisma.student.count({ where: { deletedAt: null } }),
      this.prisma.teacher.count({ where: { deletedAt: null } }),
      this.prisma.class.count({ where: { deletedAt: null } }),
      this.prisma.homework.count({ where: { deletedAt: null } }),
      this.prisma.absence.count({ where: { date: new Date() } }),
    ]);

    return {
      counts: { students, teachers, classes, pending_homework: pendingHomework, absences_today: absencesToday },
      alerts: [],
      grade_distribution: [],
    };
  }
}

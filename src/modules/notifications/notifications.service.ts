import { Injectable, NotFoundException } from '@nestjs/common';
import { NotificationLanguage, Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { JobsService } from '../jobs/jobs.service';
import { TestPushDto } from './dto/test-push.dto';
import { normalizePagination } from '../../common/utils/pagination';

@Injectable()
export class NotificationsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jobsService: JobsService,
  ) {}

  async feed(userId: string, query: { page?: number; pageSize?: number; unreadOnly?: boolean }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.NotificationWhereInput = { userId, ...(query.unreadOnly ? { readAt: null } : {}) };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.notification.count({ where }),
      this.prisma.notification.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  async testPush(dto: TestPushDto) {
    const user = await this.prisma.user.findUnique({ where: { id: dto.userId } });
    if (!user || user.deletedAt) throw new NotFoundException('User not found');
    const job = await this.jobsService.create('notifications.test-push', dto);
    void this.jobsService.run(job.id, async () => {
      await this.prisma.notification.create({
        data: {
          userId: dto.userId,
          title: dto.title,
          body: dto.body,
          language: dto.language ?? NotificationLanguage.AR,
        },
      });
      return { sent: true };
    });
    return { job_id: job.id, status: 'queued' };
  }

  private toResponse(item: { id: string; userId: string; title: string; body: string; language: NotificationLanguage; readAt: Date | null; createdAt: Date }) {
    return { notification_id: item.id, user_id: item.userId, title: item.title, body: item.body, language: item.language, read_at: item.readAt, created_at: item.createdAt };
  }
}

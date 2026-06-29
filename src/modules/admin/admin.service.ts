import { Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';

@Injectable()
export class AdminService {
  constructor(private readonly prisma: PrismaService) {}

  listGradingRules() {
    return this.prisma.gradingRule.findMany({ where: { deletedAt: null }, orderBy: { createdAt: 'desc' } });
  }

  replaceGradingRules(rules: Array<{ name: string; description?: string; expression: string; active?: boolean }>) {
    return this.prisma.$transaction(async (tx) => {
      await tx.gradingRule.deleteMany({});
      return tx.gradingRule.createMany({ data: rules.map((rule) => ({ ...rule, active: rule.active ?? true })) });
    });
  }

  async logs(query: { page?: number; pageSize?: number; level?: string; from?: string; to?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.LogEntryWhereInput = {
      ...(query.level ? { level: query.level.toUpperCase() as never } : {}),
      ...(query.from ? { createdAt: { gte: new Date(query.from) } } : {}),
      ...(query.to ? { createdAt: { lte: new Date(query.to) } } : {}),
    };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.logEntry.count({ where }),
      this.prisma.logEntry.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items };
  }
}

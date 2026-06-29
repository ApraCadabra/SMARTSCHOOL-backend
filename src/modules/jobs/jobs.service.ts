import { Injectable, NotFoundException } from '@nestjs/common';
import { JobStatus as PrismaJobStatus } from '@prisma/client';
import { PrismaService } from '../../prisma/prisma.service';

@Injectable()
export class JobsService {
  constructor(private readonly prisma: PrismaService) {}

  async create(type: string, payload?: unknown) {
    return this.prisma.job.create({ data: { type, payload: payload as never, status: PrismaJobStatus.QUEUED } });
  }

  async start(jobId: string): Promise<void> {
    await this.prisma.job.update({ where: { id: jobId }, data: { status: PrismaJobStatus.RUNNING, startedAt: new Date() } });
  }

  async succeed(jobId: string, result?: unknown, summary?: string): Promise<void> {
    await this.prisma.job.update({
      where: { id: jobId },
      data: { status: PrismaJobStatus.SUCCEEDED, finishedAt: new Date(), progressPercent: 100, result: result as never, summary },
    });
  }

  async fail(jobId: string, error: unknown): Promise<void> {
    await this.prisma.job.update({
      where: { id: jobId },
      data: { status: PrismaJobStatus.FAILED, finishedAt: new Date(), error: error as never },
    });
  }

  async findOne(jobId: string) {
    const job = await this.prisma.job.findUnique({ where: { id: jobId } });
    if (!job) {
      throw new NotFoundException('Job not found');
    }
    return this.toResponse(job);
  }

  async run<T>(jobId: string, task: () => Promise<T>): Promise<void> {
    await this.start(jobId);
    try {
      const result = await task();
      await this.succeed(jobId, result);
    } catch (error) {
      await this.fail(jobId, { message: error instanceof Error ? error.message : 'Job failed' });
    }
  }

  private toResponse(job: { id: string; status: PrismaJobStatus; progressPercent: number; startedAt: Date | null; finishedAt: Date | null; summary: string | null; error: unknown }) {
    return {
      job_id: job.id,
      status: job.status.toLowerCase(),
      progress_percent: job.progressPercent,
      started_at: job.startedAt,
      finished_at: job.finishedAt,
      summary: job.summary,
      error: job.error,
    };
  }
}

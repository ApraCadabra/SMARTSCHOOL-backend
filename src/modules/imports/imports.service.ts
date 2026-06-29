import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../../prisma/prisma.service';
import { JobsService } from '../jobs/jobs.service';
import { ImportOptionsDto } from './dto/import-options.dto';
import { CreateGradeDto } from '../grades/dto/create-grade.dto';

@Injectable()
export class ImportsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jobsService: JobsService,
  ) {}

  async startStudentImport(file: Express.Multer.File | undefined, options: ImportOptionsDto) {
    if (!file) throw new NotFoundException('Import file is required');
    const job = await this.jobsService.create('imports.students', { options, file: file.originalname });
    void this.jobsService.run(job.id, async () => ({ imported: 0, dry_run: options.dry_run ?? true }));
    return { job_id: job.id, status: 'queued' };
  }

  async startGradeImport(file: Express.Multer.File | undefined, options: ImportOptionsDto) {
    if (!file) throw new NotFoundException('Import file is required');
    const job = await this.jobsService.create('imports.grades', { options, file: file.originalname });
    void this.jobsService.run(job.id, async () => ({ imported: 0, dry_run: options.dry_run ?? true }));
    return { job_id: job.id, status: 'queued' };
  }
}

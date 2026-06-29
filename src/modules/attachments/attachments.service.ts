import { Injectable, NotFoundException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { Prisma } from '@prisma/client';
import { mkdir, writeFile } from 'fs/promises';
import * as path from 'path';
import { randomUUID } from 'crypto';
import { PrismaService } from '../../prisma/prisma.service';
import { normalizePagination } from '../../common/utils/pagination';
import { UploadAttachmentDto } from './dto/upload-attachment.dto';

@Injectable()
export class AttachmentsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly configService: ConfigService,
  ) {}

  async upload(file: Express.Multer.File | undefined, dto: UploadAttachmentDto, uploadedById: string) {
    if (!file) throw new NotFoundException('Attachment file is required');
    const uploadDir = this.configService.get<string>('UPLOAD_DIR') ?? './uploads';
    await mkdir(uploadDir, { recursive: true });
    const safeName = `${randomUUID()}-${file.originalname}`;
    const filePath = path.join(uploadDir, safeName);
    await writeFile(filePath, file.buffer);

    const attachment = await this.prisma.attachment.create({
      data: {
        fileName: file.originalname,
        mimeType: file.mimetype,
        sizeBytes: file.size,
        path: filePath,
        purpose: dto.purpose ?? 'OTHER',
        studentId: dto.studentId,
        uploadedById,
        notes: dto.notes,
      },
    });

    return this.toResponse(attachment);
  }

  async list(query: { page?: number; pageSize?: number; search?: string }) {
    const { skip, take, page, pageSize } = normalizePagination(query);
    const where: Prisma.AttachmentWhereInput = {
      deletedAt: null,
      ...(query.search
        ? {
            OR: [
              { fileName: { contains: query.search, mode: 'insensitive' } },
              { mimeType: { contains: query.search, mode: 'insensitive' } },
              { notes: { contains: query.search, mode: 'insensitive' } },
            ],
          }
        : {}),
    };
    const [totalItems, items] = await this.prisma.$transaction([
      this.prisma.attachment.count({ where }),
      this.prisma.attachment.findMany({ where, skip, take, orderBy: { createdAt: 'desc' } }),
    ]);
    return { meta: { page, pageSize, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / pageSize)) }, items: items.map((item) => this.toResponse(item)) };
  }

  private toResponse(item: { id: string; fileName: string; mimeType: string; sizeBytes: number; uploadedById: string; createdAt: Date }) {
    return { attachment_id: item.id, file_name: item.fileName, mime_type: item.mimeType, size_bytes: item.sizeBytes, uploaded_by: item.uploadedById, created_at: item.createdAt };
  }
}

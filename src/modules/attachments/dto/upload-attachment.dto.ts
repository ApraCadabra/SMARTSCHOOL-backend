import { ApiPropertyOptional } from '@nestjs/swagger';
import { AttachmentPurpose } from '@prisma/client';
import { IsEnum, IsOptional, IsString, IsUUID } from 'class-validator';

export class UploadAttachmentDto {
  @ApiPropertyOptional({ enum: AttachmentPurpose })
  @IsOptional()
  @IsEnum(AttachmentPurpose)
  purpose?: AttachmentPurpose;

  @ApiPropertyOptional({ format: 'uuid' })
  @IsOptional()
  @IsUUID()
  studentId?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  notes?: string;
}

import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import { IsEnum, IsString, IsUUID } from 'class-validator';
import { NotificationLanguage } from '@prisma/client';

export class TestPushDto {
  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  userId!: string;

  @ApiProperty()
  @IsString()
  title!: string;

  @ApiProperty()
  @IsString()
  body!: string;

  @ApiPropertyOptional({ enum: NotificationLanguage, default: NotificationLanguage.AR })
  @IsEnum(NotificationLanguage)
  language?: NotificationLanguage;
}

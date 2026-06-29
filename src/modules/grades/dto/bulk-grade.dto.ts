import { ApiProperty } from '@nestjs/swagger';
import { Type } from 'class-transformer';
import { ArrayNotEmpty, IsArray, IsIn, ValidateNested } from 'class-validator';
import { CreateGradeDto } from './create-grade.dto';

export class BulkGradeDto {
  @ApiProperty({ type: [CreateGradeDto] })
  @IsArray()
  @ArrayNotEmpty()
  @ValidateNested({ each: true })
  @Type(() => CreateGradeDto)
  rows!: CreateGradeDto[];

  @ApiProperty({ enum: ['upsert', 'insert'], default: 'upsert', required: false })
  @IsIn(['upsert', 'insert'])
  mode?: 'upsert' | 'insert';
}

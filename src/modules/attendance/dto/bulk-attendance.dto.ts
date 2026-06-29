import { ApiProperty } from '@nestjs/swagger';
import { DayOfWeek } from '@prisma/client';
import { Type } from 'class-transformer';
import { IsArray, IsBoolean, IsEnum, IsInt, IsOptional, IsUUID, Min, ValidateNested } from 'class-validator';

export class AttendanceRowDto {
  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  studentId!: string;

  @ApiProperty()
  @IsBoolean()
  present!: boolean;

  @ApiProperty({ required: false })
  @IsOptional()
  @Type(() => String)
  excuse?: string;
}

export class BulkAttendanceDto {
  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  classId!: string;

  @ApiProperty({ enum: DayOfWeek })
  @IsEnum(DayOfWeek)
  day!: DayOfWeek;

  @ApiProperty()
  @IsInt()
  @Min(1)
  session!: number;

  @ApiProperty({ type: [AttendanceRowDto] })
  @IsArray()
  @ValidateNested({ each: true })
  @Type(() => AttendanceRowDto)
  rows!: AttendanceRowDto[];

  @ApiProperty({ required: false, default: false })
  @IsOptional()
  @IsBoolean()
  overrideExisting?: boolean;
}

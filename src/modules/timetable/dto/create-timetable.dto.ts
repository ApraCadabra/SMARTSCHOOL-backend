import { ApiProperty } from '@nestjs/swagger';
import { DayOfWeek } from '@prisma/client';
import { IsEnum, IsInt, IsUUID, Min } from 'class-validator';

export class CreateTimetableDto {
  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  classSubjectId!: string;

  @ApiProperty({ enum: DayOfWeek })
  @IsEnum(DayOfWeek)
  day!: DayOfWeek;

  @ApiProperty()
  @IsInt()
  @Min(1)
  session!: number;
}

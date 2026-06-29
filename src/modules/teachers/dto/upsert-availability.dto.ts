import { ApiProperty } from '@nestjs/swagger';
import { DayOfWeek } from '@prisma/client';
import { IsEnum, IsInt, Min } from 'class-validator';

export class UpsertAvailabilityDto {
  @ApiProperty({ enum: DayOfWeek })
  @IsEnum(DayOfWeek)
  day!: DayOfWeek;

  @ApiProperty()
  @IsInt()
  @Min(1)
  session!: number;
}

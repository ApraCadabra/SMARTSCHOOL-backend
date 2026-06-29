import { ApiProperty } from '@nestjs/swagger';
import { IsInt, IsString, MaxLength, Min } from 'class-validator';

export class CreateGradeTypeDto {
  @ApiProperty()
  @IsString()
  @MaxLength(50)
  name!: string;

  @ApiProperty()
  @IsInt()
  @Min(1)
  total!: number;
}

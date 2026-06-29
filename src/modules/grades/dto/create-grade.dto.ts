import { ApiProperty } from '@nestjs/swagger';
import { IsInt, IsUUID, Min } from 'class-validator';

export class CreateGradeDto {
  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  studentId!: string;

  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  classSubjectId!: string;

  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  gradeTypeId!: string;

  @ApiProperty()
  @IsInt()
  @Min(0)
  value!: number;
}

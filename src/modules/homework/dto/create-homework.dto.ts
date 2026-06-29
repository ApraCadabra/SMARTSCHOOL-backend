import { ApiProperty } from '@nestjs/swagger';
import { IsDateString, IsString, IsUUID } from 'class-validator';

export class CreateHomeworkDto {
  @ApiProperty({ format: 'uuid' })
  @IsUUID()
  classSubjectId!: string;

  @ApiProperty()
  @IsString()
  details!: string;

  @ApiProperty({ format: 'date' })
  @IsDateString()
  date!: string;
}

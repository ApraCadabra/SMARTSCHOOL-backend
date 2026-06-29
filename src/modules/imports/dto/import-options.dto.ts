import { ApiPropertyOptional } from '@nestjs/swagger';
import { IsOptional, IsString } from 'class-validator';

export class ImportOptionsDto {
  @ApiPropertyOptional({ default: true })
  @IsOptional()
  dry_run?: boolean;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  mapping_profile_id?: string;
}

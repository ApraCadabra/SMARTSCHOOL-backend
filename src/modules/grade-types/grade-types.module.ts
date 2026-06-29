import { Module } from '@nestjs/common';
import { GradeTypesController } from './grade-types.controller';
import { GradeTypesService } from './grade-types.service';

@Module({
  controllers: [GradeTypesController],
  providers: [GradeTypesService],
  exports: [GradeTypesService],
})
export class GradeTypesModule {}

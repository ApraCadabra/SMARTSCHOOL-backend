import { Module } from '@nestjs/common';
import { JobsModule } from '../jobs/jobs.module';
import { GradesController } from './grades.controller';
import { GradesService } from './grades.service';

@Module({
  imports: [JobsModule],
  controllers: [GradesController],
  providers: [GradesService],
})
export class GradesModule {}

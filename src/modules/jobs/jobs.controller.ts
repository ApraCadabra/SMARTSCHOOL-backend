import { Controller, Get, Param, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { JobsService } from './jobs.service';

@ApiTags('Jobs')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('jobs')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
export class JobsController {
  constructor(private readonly jobsService: JobsService) {}

  @Get(':job_id')
  findOne(@Param('job_id') jobId: string) {
    return this.jobsService.findOne(jobId);
  }
}

import { Body, Controller, Delete, Get, Param, Patch, Post, Put, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateTeacherDto } from './dto/create-teacher.dto';
import { UpdateTeacherDto } from './dto/update-teacher.dto';
import { UpsertAvailabilityDto } from './dto/upsert-availability.dto';
import { TeachersService } from './teachers.service';

@ApiTags('Teachers')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('teachers')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
export class TeachersController {
  constructor(private readonly teachersService: TeachersService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('q') search?: string) {
    return this.teachersService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, search });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  create(@Body() dto: CreateTeacherDto) {
    return this.teachersService.create(dto);
  }

  @Get(':teacher_id')
  findOne(@Param('teacher_id') teacherId: string) {
    return this.teachersService.findOne(teacherId);
  }

  @Patch(':teacher_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  update(@Param('teacher_id') teacherId: string, @Body() dto: UpdateTeacherDto) {
    return this.teachersService.update(teacherId, dto);
  }

  @Delete(':teacher_id')
  @Roles(RoleName.ADMIN)
  async archive(@Param('teacher_id') teacherId: string): Promise<{ message: string }> {
    await this.teachersService.archive(teacherId);
    return { message: 'Deleted' };
  }

  @Get(':teacher_id/availability')
  listAvailability(@Param('teacher_id') teacherId: string) {
    return this.teachersService.listAvailability(teacherId);
  }

  @Put(':teacher_id/availability')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  replaceAvailability(@Param('teacher_id') teacherId: string, @Body() slots: UpsertAvailabilityDto[]) {
    return this.teachersService.replaceAvailability(teacherId, slots);
  }
}

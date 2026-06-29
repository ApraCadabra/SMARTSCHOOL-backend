import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateTimetableDto } from './dto/create-timetable.dto';
import { UpdateTimetableDto } from './dto/update-timetable.dto';
import { TimetableService } from './timetable.service';

@ApiTags('Timetable')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('timetable')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class TimetableController {
  constructor(private readonly timetableService: TimetableService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('class_id') classId?: string, @Query('day') day?: string, @Query('session') session?: string) {
    return this.timetableService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, classId, day, session: session ? Number(session) : undefined });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  create(@Body() dto: CreateTimetableDto) {
    return this.timetableService.create(dto);
  }

  @Get(':timetable_id')
  findOne(@Param('timetable_id') timetableId: string) {
    return this.timetableService.findOne(timetableId);
  }

  @Patch(':timetable_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  update(@Param('timetable_id') timetableId: string, @Body() dto: UpdateTimetableDto) {
    return this.timetableService.update(timetableId, dto);
  }

  @Delete(':timetable_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  async delete(@Param('timetable_id') timetableId: string): Promise<{ message: string }> {
    await this.timetableService.delete(timetableId);
    return { message: 'Deleted' };
  }
}

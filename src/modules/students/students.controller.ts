import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../../src/common/constants/roles';
import { CurrentUser } from '../../common/decorators/current-user.decorator';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateAbsenceDto } from './dto/create-absence.dto';
import { CreateStudentDto } from './dto/create-student.dto';
import { UpdateStudentDto } from './dto/update-student.dto';
import { StudentsService } from './students.service';

@ApiTags('Students')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('students')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class StudentsController {
  constructor(private readonly studentsService: StudentsService) {}

  @Get()
  list(
    @Query('page') page?: string,
    @Query('pageSize') pageSize?: string,
    @Query('q') search?: string,
    @Query('class_id') classId?: string,
    @Query('guardian_id') guardianId?: string,
    @CurrentUser() user?: { userId?: string; role?: string },
  ) {
    return this.studentsService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, search, classId, guardianId }, user);
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  create(@Body() dto: CreateStudentDto) {
    return this.studentsService.create(dto);
  }

  @Get(':student_id')
  findOne(@Param('student_id') studentId: string, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.studentsService.findOne(studentId, user);
  }

  @Patch(':student_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  update(@Param('student_id') studentId: string, @Body() dto: UpdateStudentDto) {
    return this.studentsService.update(studentId, dto);
  }

  @Delete(':student_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  async archive(@Param('student_id') studentId: string): Promise<{ message: string }> {
    await this.studentsService.archive(studentId);
    return { message: 'Archived' };
  }

  @Get(':student_id/absences')
  listAbsences(@Param('student_id') studentId: string, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.studentsService.listAbsences(studentId, user);
  }

  @Post(':student_id/absences')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  createAbsence(@Param('student_id') studentId: string, @Body() dto: CreateAbsenceDto) {
    return this.studentsService.createAbsence(studentId, dto);
  }
}

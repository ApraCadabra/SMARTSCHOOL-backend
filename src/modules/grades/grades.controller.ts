import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { CurrentUser } from '../../common/decorators/current-user.decorator';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { BulkGradeDto } from './dto/bulk-grade.dto';
import { CreateGradeDto } from './dto/create-grade.dto';
import { UpdateGradeDto } from './dto/update-grade.dto';
import { GradesService } from './grades.service';

@ApiTags('Grades')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('grades')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class GradesController {
  constructor(private readonly gradesService: GradesService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('student_id') studentId?: string, @Query('class_s_id') classSubjectId?: string, @Query('grades_t_id') gradeTypeId?: string) {
    return this.gradesService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, studentId, classSubjectId, gradeTypeId });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  create(@Body() dto: CreateGradeDto, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.gradesService.create(dto, user);
  }

  @Patch(':grades_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  update(@Param('grades_id') gradeId: string, @Body() dto: UpdateGradeDto, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.gradesService.update(gradeId, dto, user);
  }

  @Delete(':grades_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  async delete(@Param('grades_id') gradeId: string): Promise<{ message: string }> {
    await this.gradesService.delete(gradeId);
    return { message: 'Deleted' };
  }

  @Post('bulk')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  bulk(@Body() dto: BulkGradeDto, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.gradesService.bulk(dto, user);
  }
}

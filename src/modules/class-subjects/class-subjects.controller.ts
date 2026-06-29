import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateClassSubjectDto } from './dto/create-class-subject.dto';
import { UpdateClassSubjectDto } from './dto/update-class-subject.dto';
import { ClassSubjectsService } from './class-subjects.service';

@ApiTags('ClassSubjects')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('class-subjects')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class ClassSubjectsController {
  constructor(private readonly classSubjectsService: ClassSubjectsService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('class_id') classId?: string, @Query('teacher_id') teacherId?: string, @Query('subject_id') subjectId?: string) {
    return this.classSubjectsService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, classId, teacherId, subjectId });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  create(@Body() dto: CreateClassSubjectDto) {
    return this.classSubjectsService.create(dto);
  }

  @Get(':class_s_id')
  findOne(@Param('class_s_id') classSubjectId: string) {
    return this.classSubjectsService.findOne(classSubjectId);
  }

  @Patch(':class_s_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  update(@Param('class_s_id') classSubjectId: string, @Body() dto: UpdateClassSubjectDto) {
    return this.classSubjectsService.update(classSubjectId, dto);
  }

  @Delete(':class_s_id')
  @Roles(RoleName.ADMIN)
  async delete(@Param('class_s_id') classSubjectId: string): Promise<{ message: string }> {
    await this.classSubjectsService.delete(classSubjectId);
    return { message: 'Deleted' };
  }
}

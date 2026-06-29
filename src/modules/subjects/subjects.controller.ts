import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateSubjectDto } from './dto/create-subject.dto';
import { UpdateSubjectDto } from './dto/update-subject.dto';
import { SubjectsService } from './subjects.service';

@ApiTags('Subjects')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('subjects')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class SubjectsController {
  constructor(private readonly subjectsService: SubjectsService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('year') year?: string, @Query('q') search?: string) {
    return this.subjectsService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, year: year ? Number(year) : undefined, search });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  create(@Body() dto: CreateSubjectDto) {
    return this.subjectsService.create(dto);
  }

  @Get(':subject_id')
  findOne(@Param('subject_id') subjectId: string) {
    return this.subjectsService.findOne(subjectId);
  }

  @Patch(':subject_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  update(@Param('subject_id') subjectId: string, @Body() dto: UpdateSubjectDto) {
    return this.subjectsService.update(subjectId, dto);
  }

  @Delete(':subject_id')
  @Roles(RoleName.ADMIN)
  async delete(@Param('subject_id') subjectId: string): Promise<{ message: string }> {
    await this.subjectsService.delete(subjectId);
    return { message: 'Deleted' };
  }
}

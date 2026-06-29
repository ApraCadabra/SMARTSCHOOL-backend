import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { ClassesService } from './classes.service';
import { CreateClassDto } from './dto/create-class.dto';
import { UpdateClassDto } from './dto/update-class.dto';

@ApiTags('Classes')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('classes')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class ClassesController {
  constructor(private readonly classesService: ClassesService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('year') year?: string) {
    return this.classesService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, year: year ? Number(year) : undefined });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  create(@Body() dto: CreateClassDto) {
    return this.classesService.create(dto);
  }

  @Get(':class_id')
  findOne(@Param('class_id') classId: string) {
    return this.classesService.findOne(classId);
  }

  @Patch(':class_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  update(@Param('class_id') classId: string, @Body() dto: UpdateClassDto) {
    return this.classesService.update(classId, dto);
  }

  @Delete(':class_id')
  @Roles(RoleName.ADMIN)
  async delete(@Param('class_id') classId: string): Promise<{ message: string }> {
    await this.classesService.delete(classId);
    return { message: 'Deleted' };
  }

  @Get(':class_id/students')
  listStudents(@Param('class_id') classId: string) {
    return this.classesService.listStudents(classId);
  }
}

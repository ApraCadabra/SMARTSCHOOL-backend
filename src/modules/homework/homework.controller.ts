import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { CurrentUser } from '../../common/decorators/current-user.decorator';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateHomeworkDto } from './dto/create-homework.dto';
import { UpdateHomeworkDto } from './dto/update-homework.dto';
import { HomeworkService } from './homework.service';

@ApiTags('Homework')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('homework')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class HomeworkController {
  constructor(private readonly homeworkService: HomeworkService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('class_s_id') classSubjectId?: string, @Query('date') date?: string) {
    return this.homeworkService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, classSubjectId, date });
  }

  @Post()
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  create(@Body() dto: CreateHomeworkDto, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.homeworkService.create(dto, user);
  }

  @Get(':homework_id')
  findOne(@Param('homework_id') homeworkId: string) {
    return this.homeworkService.findOne(homeworkId);
  }

  @Patch(':homework_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  update(@Param('homework_id') homeworkId: string, @Body() dto: UpdateHomeworkDto, @CurrentUser() user?: { userId?: string; role?: string }) {
    return this.homeworkService.update(homeworkId, dto, user);
  }

  @Delete(':homework_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
  async delete(@Param('homework_id') homeworkId: string, @CurrentUser() user?: { userId?: string; role?: string }): Promise<{ message: string }> {
    await this.homeworkService.delete(homeworkId, user);
    return { message: 'Deleted' };
  }
}

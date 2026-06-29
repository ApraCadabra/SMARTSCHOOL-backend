import { Body, Controller, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateGradeTypeDto } from './dto/create-grade-type.dto';
import { UpdateGradeTypeDto } from './dto/update-grade-type.dto';
import { GradeTypesService } from './grade-types.service';

@ApiTags('GradeTypes')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('grade-types')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class GradeTypesController {
  constructor(private readonly gradeTypesService: GradeTypesService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string) {
    return this.gradeTypesService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined });
  }

  @Post()
  @Roles(RoleName.ADMIN)
  create(@Body() dto: CreateGradeTypeDto) {
    return this.gradeTypesService.create(dto);
  }

  @Patch(':grades_t_id')
  @Roles(RoleName.ADMIN)
  update(@Param('grades_t_id') gradeTypeId: string, @Body() dto: UpdateGradeTypeDto) {
    return this.gradeTypesService.update(gradeTypeId, dto);
  }
}

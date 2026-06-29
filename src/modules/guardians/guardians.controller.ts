import { Body, Controller, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { CreateGuardianDto } from './dto/create-guardian.dto';
import { UpdateGuardianDto } from './dto/update-guardian.dto';
import { GuardiansService } from './guardians.service';

@ApiTags('Guardians')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('guardians')
@Roles(RoleName.ADMIN, RoleName.SECRETARY)
export class GuardiansController {
  constructor(private readonly guardiansService: GuardiansService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('q') search?: string) {
    return this.guardiansService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, search });
  }

  @Post()
  create(@Body() dto: CreateGuardianDto) {
    return this.guardiansService.create(dto);
  }

  @Get(':guardian_id')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.PARENT)
  findOne(@Param('guardian_id') guardianId: string) {
    return this.guardiansService.findOne(guardianId);
  }

  @Patch(':guardian_id')
  update(@Param('guardian_id') guardianId: string, @Body() dto: UpdateGuardianDto) {
    return this.guardiansService.update(guardianId, dto);
  }
}

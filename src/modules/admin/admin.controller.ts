import { Body, Controller, Get, Put, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { AdminService } from './admin.service';

@ApiTags('Admin')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('admin')
@Roles(RoleName.ADMIN)
export class AdminController {
  constructor(private readonly adminService: AdminService) {}

  @Get('config/grading-rules')
  listGradingRules() {
    return this.adminService.listGradingRules();
  }

  @Put('config/grading-rules')
  replaceGradingRules(@Body() rules: Array<{ name: string; description?: string; expression: string; active?: boolean }>) {
    return this.adminService.replaceGradingRules(rules);
  }

  @Get('logs')
  logs(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('level') level?: string, @Query('from') from?: string, @Query('to') to?: string) {
    return this.adminService.logs({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, level, from, to });
  }
}

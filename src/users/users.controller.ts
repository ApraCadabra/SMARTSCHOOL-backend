import { Body, Controller, Delete, Get, Param, Patch, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { Roles } from '../common/decorators/roles.decorator';
import { RoleName } from '../common/constants/roles';
import { JwtAuthGuard } from '../common/guards/jwt-auth.guard';
import { RolesGuard } from '../common/guards/roles.guard';
import { CreateUserDto } from './dto/create-user.dto';
import { UpdateUserDto } from './dto/update-user.dto';
import { UsersService } from './users.service';

@ApiTags('Users')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('users')
@Roles(RoleName.ADMIN)
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('q') search?: string, @Query('role') role?: RoleName) {
    return this.usersService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, search, role });
  }

  @Post()
  create(@Body() dto: CreateUserDto) {
    return this.usersService.create(dto);
  }

  @Get(':user_id')
  findOne(@Param('user_id') userId: string) {
    return this.usersService.findOne(userId);
  }

  @Patch(':user_id')
  update(@Param('user_id') userId: string, @Body() dto: UpdateUserDto) {
    return this.usersService.update(userId, dto);
  }

  @Delete(':user_id')
  async disable(@Param('user_id') userId: string): Promise<{ message: string }> {
    await this.usersService.disable(userId);
    return { message: 'Disabled' };
  }
}

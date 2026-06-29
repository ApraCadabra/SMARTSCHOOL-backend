import { Body, Controller, Get, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiTags } from '@nestjs/swagger';
import { CurrentUser } from '../../common/decorators/current-user.decorator';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { TestPushDto } from './dto/test-push.dto';
import { NotificationsService } from './notifications.service';

@ApiTags('Notifications')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('notifications')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER, RoleName.PARENT)
export class NotificationsController {
  constructor(private readonly notificationsService: NotificationsService) {}

  @Get('feed')
  feed(@CurrentUser('userId') userId: string, @Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('unread_only') unreadOnly?: string) {
    return this.notificationsService.feed(userId, { page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, unreadOnly: unreadOnly === 'true' });
  }

  @Post('test-push')
  @Roles(RoleName.ADMIN, RoleName.SECRETARY)
  testPush(@Body() dto: TestPushDto) {
    return this.notificationsService.testPush(dto);
  }
}

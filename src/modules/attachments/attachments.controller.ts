import { Body, Controller, Get, Post, UploadedFile, UseGuards, UseInterceptors, Query } from '@nestjs/common';
import { ApiBearerAuth, ApiConsumes, ApiTags } from '@nestjs/swagger';
import { FileInterceptor } from '@nestjs/platform-express';
import { memoryStorage } from 'multer';
import { CurrentUser } from '../../common/decorators/current-user.decorator';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { UploadAttachmentDto } from './dto/upload-attachment.dto';
import { AttachmentsService } from './attachments.service';

@ApiTags('Attachments')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('attachments')
@Roles(RoleName.ADMIN, RoleName.SECRETARY, RoleName.TEACHER)
export class AttachmentsController {
  constructor(private readonly attachmentsService: AttachmentsService) {}

  @Post()
  @ApiConsumes('multipart/form-data')
  @UseInterceptors(FileInterceptor('file', { storage: memoryStorage() }))
  upload(@UploadedFile() file: Express.Multer.File, @Body() dto: UploadAttachmentDto, @CurrentUser('userId') userId: string) {
    return this.attachmentsService.upload(file, dto, userId);
  }

  @Get()
  list(@Query('page') page?: string, @Query('pageSize') pageSize?: string, @Query('q') search?: string) {
    return this.attachmentsService.list({ page: page ? Number(page) : undefined, pageSize: pageSize ? Number(pageSize) : undefined, search });
  }
}

import { Body, Controller, Post, UploadedFile, UseGuards, UseInterceptors } from '@nestjs/common';
import { ApiBearerAuth, ApiConsumes, ApiTags } from '@nestjs/swagger';
import { FileInterceptor } from '@nestjs/platform-express';
import { memoryStorage } from 'multer';
import { RoleName } from '../../common/constants/roles';
import { Roles } from '../../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { RolesGuard } from '../../common/guards/roles.guard';
import { ImportOptionsDto } from './dto/import-options.dto';
import { ImportsService } from './imports.service';

@ApiTags('Imports')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('imports')
@Roles(RoleName.ADMIN, RoleName.SECRETARY)
export class ImportsController {
  constructor(private readonly importsService: ImportsService) {}

  @Post('students')
  @ApiConsumes('multipart/form-data')
  @UseInterceptors(FileInterceptor('file', { storage: memoryStorage() }))
  startStudentImport(@UploadedFile() file: Express.Multer.File, @Body() options: ImportOptionsDto) {
    return this.importsService.startStudentImport(file, options);
  }

  @Post('grades')
  @ApiConsumes('multipart/form-data')
  @UseInterceptors(FileInterceptor('file', { storage: memoryStorage() }))
  startGradeImport(@UploadedFile() file: Express.Multer.File, @Body() options: ImportOptionsDto) {
    return this.importsService.startGradeImport(file, options);
  }
}

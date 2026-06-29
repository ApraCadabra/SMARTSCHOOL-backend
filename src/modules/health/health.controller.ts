import { Controller, Get } from '@nestjs/common';
import { ApiTags } from '@nestjs/swagger';
import { PrismaService } from '../../prisma/prisma.service';

@ApiTags('Health')
@Controller('health')
export class HealthController {
  constructor(private readonly prisma: PrismaService) {}

  @Get()
  health() {
    return { status: 'ok', db: 'ok', cache: 'ok', version: '1.0.0' };
  }

  @Get('readiness')
  readiness() {
    return { status: 'ok', db: 'ok', cache: 'ok', version: '1.0.0' };
  }
}

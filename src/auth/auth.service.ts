import { ForbiddenException, Injectable, NotFoundException, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { ConfigService } from '@nestjs/config';
import * as bcrypt from 'bcrypt';
import { PrismaService } from '../prisma/prisma.service';
import { LoginDto } from './dto/login.dto';
import { RefreshDto } from './dto/refresh.dto';
import { ChangePasswordDto } from './dto/change-password.dto';
import { RoleName, UserStatus } from '@prisma/client';

@Injectable()
export class AuthService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jwtService: JwtService,
    private readonly configService: ConfigService,
  ) {}

  async login(dto: LoginDto, meta?: { ip?: string; userAgent?: string }) {
    const user = await this.prisma.user.findFirst({
      where: { OR: [{ email: dto.emailOrPhone }, { phoneNumber: dto.emailOrPhone }], deletedAt: null },
      include: { role: true },
    });

    if (!user || user.status !== UserStatus.ACTIVE) {
      throw new UnauthorizedException('Invalid credentials');
    }

    const passwordMatches = await bcrypt.compare(dto.password, user.passwordHash);
    if (!passwordMatches) {
      throw new UnauthorizedException('Invalid credentials');
    }

    const session = await this.prisma.session.create({
      data: {
        userId: user.id,
        expiresAt: new Date(Date.now() + this.getInactivityWindowMs()),
        ipAddress: meta?.ip,
        userAgent: meta?.userAgent,
      },
    });

    const accessToken = await this.signAccessToken(user.id, session.id, user.role.name);
    return { accessToken, expiresInSeconds: this.getInactivityWindowMs() / 1000, user: this.toPublicUser(user), sessionId: session.id };
  }

  async refresh(dto: RefreshDto) {
    const payload = this.jwtService.verify<{ sub: string; sessionId: string }>(dto.refreshToken, {
      secret: this.configService.getOrThrow<string>('JWT_SECRET'),
    });

    const session = await this.prisma.session.findUnique({
      where: { id: payload.sessionId },
      include: { user: { include: { role: true } } },
    });

    if (!session || session.revokedAt || session.expiresAt.getTime() < Date.now()) {
      throw new UnauthorizedException('Session expired');
    }

    const accessToken = await this.signAccessToken(session.user.id, session.id, session.user.role.name);
    await this.prisma.session.update({
      where: { id: session.id },
      data: { lastSeenAt: new Date(), expiresAt: new Date(Date.now() + this.getInactivityWindowMs()) },
    });

    return { accessToken, expiresInSeconds: this.getInactivityWindowMs() / 1000, user: this.toPublicUser(session.user), sessionId: session.id };
  }

  async logout(sessionId: string): Promise<void> {
    await this.prisma.session.updateMany({
      where: { id: sessionId, revokedAt: null },
      data: { revokedAt: new Date() },
    });
  }

  async me(userId: string) {
    const user = await this.prisma.user.findUnique({
      where: { id: userId },
      include: { role: true, teacher: true, guardian: true },
    });

    if (!user) {
      throw new NotFoundException('User not found');
    }

    return {
      user: this.toPublicUser(user),
      permissions: [user.role.name],
      profile: user.teacher ?? user.guardian ?? null,
    };
  }

  async changePassword(userId: string, dto: ChangePasswordDto): Promise<void> {
    const user = await this.prisma.user.findUnique({ where: { id: userId } });
    if (!user) {
      throw new NotFoundException('User not found');
    }

    const matches = await bcrypt.compare(dto.currentPassword, user.passwordHash);
    if (!matches) {
      throw new ForbiddenException('Current password is invalid');
    }

    const passwordHash = await bcrypt.hash(dto.newPassword, 12);
    await this.prisma.user.update({ where: { id: userId }, data: { passwordHash } });
    await this.prisma.session.updateMany({ where: { userId, revokedAt: null }, data: { revokedAt: new Date() } });
  }

  async assertSessionIsActive(sessionId: string): Promise<void> {
    const session = await this.prisma.session.findUnique({ where: { id: sessionId } });
    if (!session || session.revokedAt || session.expiresAt.getTime() < Date.now()) {
      throw new UnauthorizedException('Session expired');
    }
  }

  private async signAccessToken(userId: string, sessionId: string, role: RoleName): Promise<string> {
    return this.jwtService.signAsync(
      { sub: userId, sessionId, role },
      {
        secret: this.configService.getOrThrow<string>('JWT_SECRET'),
        expiresIn: this.configService.get<string>('JWT_EXPIRES_IN') ?? '30m',
      },
    );
  }

  private toPublicUser(user: { id: string; email: string; name: string; phoneNumber: string | null; role: { name: string } }) {
    return {
      user_id: user.id,
      email: user.email,
      role: user.role.name,
      name: user.name,
      phone_number: user.phoneNumber,
    };
  }

  private getInactivityWindowMs(): number {
    return 30 * 60 * 1000;
  }
}

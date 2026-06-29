import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { AppController } from './app.controller';
import { AuthModule } from './auth/auth.module';
import { AdminModule } from './modules/admin/admin.module';
import { AttachmentsModule } from './modules/attachments/attachments.module';
import { AttendanceModule } from './modules/attendance/attendance.module';
import { ClassSubjectsModule } from './modules/class-subjects/class-subjects.module';
import { ClassesModule } from './modules/classes/classes.module';
import { DashboardModule } from './modules/dashboard/dashboard.module';
import { GradeTypesModule } from './modules/grade-types/grade-types.module';
import { GradesModule } from './modules/grades/grades.module';
import { GuardiansModule } from './modules/guardians/guardians.module';
import { HealthModule } from './modules/health/health.module';
import { HomeworkModule } from './modules/homework/homework.module';
import { ImportsModule } from './modules/imports/imports.module';
import { JobsModule } from './modules/jobs/jobs.module';
import { NotificationsModule } from './modules/notifications/notifications.module';
import { StudentsModule } from './modules/students/students.module';
import { SubjectsModule } from './modules/subjects/subjects.module';
import { TeachersModule } from './modules/teachers/teachers.module';
import { TimetableModule } from './modules/timetable/timetable.module';
import { PermissionsModule } from './permissions/permissions.module';
import { PrismaModule } from './prisma/prisma.module';
import { RolesModule } from './roles/roles.module';
import { UsersModule } from './users/users.module';

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true }),
    PrismaModule,
    RolesModule,
    PermissionsModule,
    UsersModule,
    AuthModule,
    JobsModule,
    StudentsModule,
    TeachersModule,
    GuardiansModule,
    ClassesModule,
    SubjectsModule,
    ClassSubjectsModule,
    TimetableModule,
    HomeworkModule,
    AttendanceModule,
    GradeTypesModule,
    GradesModule,
    ImportsModule,
    AttachmentsModule,
    NotificationsModule,
    DashboardModule,
    AdminModule,
    HealthModule,
  ],
  controllers: [AppController],
})
export class AppModule {}

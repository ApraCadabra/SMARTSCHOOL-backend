import { Navigate, Route, Routes } from "react-router-dom";

import { RequireAuth, RequirePermission } from "@/auth/RequireAuth";
import { AppLayout } from "@/components/layout/AppLayout";
import { AccountPage } from "@/pages/AccountPage";
import { AuditLogPage } from "@/pages/admin/AuditLogPage";
import { ImportsPage } from "@/pages/admin/ImportsPage";
import { RolesPage } from "@/pages/admin/RolesPage";
import { UsersPage } from "@/pages/admin/UsersPage";
import { AcademicYearsPage } from "@/pages/academic/AcademicYearsPage";
import { ClassDetailPage } from "@/pages/academic/ClassDetailPage";
import { ClassesPage } from "@/pages/academic/ClassesPage";
import { SubjectsPage } from "@/pages/academic/SubjectsPage";
import { AttendancePage } from "@/pages/attendance/AttendancePage";
import { DashboardPage } from "@/pages/DashboardPage";
import { GradingPage } from "@/pages/grading/GradingPage";
import { HomeworkPage } from "@/pages/homework/HomeworkPage";
import { LoginPage } from "@/pages/LoginPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { GuardiansPage } from "@/pages/people/GuardiansPage";
import { TeacherAvailabilityPage } from "@/pages/people/TeacherAvailabilityPage";
import { TeachersPage } from "@/pages/people/TeachersPage";
import { StudentDetailPage } from "@/pages/students/StudentDetailPage";
import { StudentsListPage } from "@/pages/students/StudentsListPage";
import { TimetablePage } from "@/pages/timetable/TimetablePage";

export default function App() {
    return (
        <Routes>
            <Route path="/login" element={<LoginPage />} />

            <Route element={<RequireAuth />}>
                <Route element={<AppLayout />}>
                    <Route index element={<DashboardPage />} />
                    <Route path="account" element={<AccountPage />} />

                    <Route
                        element={
                            <RequirePermission permission="students.read" />
                        }
                    >
                        <Route path="students" element={<StudentsListPage />} />
                        <Route
                            path="students/:studentId"
                            element={<StudentDetailPage />}
                        />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="attendance.read" />
                        }
                    >
                        <Route path="attendance" element={<AttendancePage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="homework.read" />
                        }
                    >
                        <Route path="homework" element={<HomeworkPage />} />
                    </Route>

                    <Route
                        element={<RequirePermission permission="grades.read" />}
                    >
                        <Route path="grading" element={<GradingPage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="academic_years.read" />
                        }
                    >
                        <Route
                            path="academic-years"
                            element={<AcademicYearsPage />}
                        />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="classes.read" />
                        }
                    >
                        <Route path="classes" element={<ClassesPage />} />
                        <Route
                            path="classes/:classId"
                            element={<ClassDetailPage />}
                        />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="subjects.read" />
                        }
                    >
                        <Route path="subjects" element={<SubjectsPage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="timetable.read" />
                        }
                    >
                        <Route path="timetable" element={<TimetablePage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="teachers.read" />
                        }
                    >
                        <Route
                            path="teacher-availability"
                            element={<TeacherAvailabilityPage />}
                        />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="teachers.read" />
                        }
                    >
                        <Route path="teachers" element={<TeachersPage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="guardians.read" />
                        }
                    >
                        <Route path="guardians" element={<GuardiansPage />} />
                    </Route>

                    <Route
                        element={<RequirePermission permission="users.read" />}
                    >
                        <Route path="admin/users" element={<UsersPage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="roles.manage" />
                        }
                    >
                        <Route path="admin/roles" element={<RolesPage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="imports.students" />
                        }
                    >
                        <Route path="admin/imports" element={<ImportsPage />} />
                    </Route>

                    <Route
                        element={
                            <RequirePermission permission="audit_logs.read" />
                        }
                    >
                        <Route
                            path="admin/audit-log"
                            element={<AuditLogPage />}
                        />
                    </Route>

                    <Route path="*" element={<NotFoundPage />} />
                </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
}

import type { IconName } from "@/icons/Icon";

export interface NavItem {
    to: string;
    label: string;
    icon: IconName;
    permission?: string;
}

export interface NavGroup {
    label: string;
    items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
    {
        label: "عام",
        items: [
            {
                to: "/",
                label: "لوحة التحكم",
                icon: "dashboard",
                permission: "dashboard.read",
            },
        ],
    },
    {
        label: "شؤون الطلاب",
        items: [
            {
                to: "/students",
                label: "الطلاب",
                icon: "students",
                permission: "students.read",
            },
            {
                to: "/attendance",
                label: "الحضور والغياب",
                icon: "attendance",
                permission: "attendance.read",
            },
            {
                to: "/homework",
                label: "الواجبات",
                icon: "homework",
                permission: "homework.read",
            },
            {
                to: "/grading",
                label: "الدرجات والامتحانات",
                icon: "grading",
                permission: "grades.read",
            },
        ],
    },
    {
        label: "الهيكل الأكاديمي",
        items: [
            {
                to: "/academic-years",
                label: "الأعوام الدراسية",
                icon: "calendar",
                permission: "academic_years.read",
            },
            {
                to: "/classes",
                label: "الفصول الدراسية",
                icon: "classes",
                permission: "classes.read",
            },
            {
                to: "/subjects",
                label: "المواد الدراسية",
                icon: "subjects",
                permission: "subjects.read",
            },
            {
                to: "/timetable",
                label: "الجدول الدراسي",
                icon: "timetable",
                permission: "timetable.read",
            },
            {
                to: "/teacher-availability",
                label: "توفر المعلمين",
                icon: "clock",
                permission: "teachers.read",
            },
        ],
    },
    {
        label: "الطاقم",
        items: [
            {
                to: "/teachers",
                label: "المعلمون",
                icon: "teacher",
                permission: "teachers.read",
            },
            {
                to: "/guardians",
                label: "أولياء الأمور",
                icon: "guardian",
                permission: "guardians.read",
            },
        ],
    },
    {
        label: "الإدارة",
        items: [
            {
                to: "/admin/users",
                label: "المستخدمون",
                icon: "users",
                permission: "users.read",
            },
            {
                to: "/admin/roles",
                label: "الأدوار والصلاحيات",
                icon: "roles",
                permission: "roles.manage",
            },
            {
                to: "/admin/imports",
                label: "استيراد الطلاب",
                icon: "import",
                permission: "imports.students",
            },
            {
                to: "/admin/audit-log",
                label: "سجل النشاط",
                icon: "audit",
                permission: "audit_logs.read",
            },
        ],
    },
];

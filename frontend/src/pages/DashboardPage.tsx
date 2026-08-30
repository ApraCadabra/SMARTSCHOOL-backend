import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { DashboardApi } from '@/api/endpoints'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { Icon } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

export function DashboardPage() {
  const { can, isAdmin } = useAuth()
  const { t } = useLocale()
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: DashboardApi.summary,
  })

  const tiles = [
    { label: t('إجمالي الطلاب'), value: data?.students, tone: 'primary', to: '/students', perm: 'students.read' },
    { label: t('المعلمون'), value: data?.teachers, tone: 'info', to: '/teachers', perm: 'teachers.read' },
    { label: t('الفصول الدراسية'), value: data?.classes, tone: 'accent', to: '/classes', perm: 'classes.read' },
    { label: t('غياب اليوم'), value: data?.absent_today, tone: 'danger', to: '/attendance', perm: 'attendance.read' },
  ] as const

  return (
    <div>
      <PageHeader title={t('لوحة التحكم')} subtitle={t('نظرة عامة على نشاط المدرسة اليوم')} />

      <div className="stat-grid">
        {tiles
          .filter((t) => isAdmin || can(t.perm))
          .map((tile) => (
            <Link key={tile.label} to={tile.to} className={`stat-tile stat-tile--${tile.tone}`} style={{ textDecoration: 'none', color: 'inherit' }}>
              <span className="stat-tile__bar" />
              <div className="stat-tile__label">{tile.label}</div>
              <div className="stat-tile__value mono-num">{isLoading ? '—' : (tile.value ?? 0)}</div>
            </Link>
          ))}
      </div>

      <div className="card">
        <div className="card__header">
          <h2>{t('روابط سريعة')}</h2>
        </div>
        <div className="card__body" style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
          {can('attendance.mark') && (
            <Link className="btn btn--secondary" to="/attendance">
              <Icon name="attendance" width={15} height={15} />
              {t('تسجيل حضور اليوم')}
            </Link>
          )}
          {can('students.manage') && (
            <Link className="btn btn--secondary" to="/students">
              <Icon name="students" width={15} height={15} />
              {t('تسجيل طالب جديد')}
            </Link>
          )}
          {can('homework.manage') && (
            <Link className="btn btn--secondary" to="/homework">
              <Icon name="homework" width={15} height={15} />
              {t('إضافة واجب')}
            </Link>
          )}
          {can('timetable.manage') && (
            <Link className="btn btn--secondary" to="/timetable">
              <Icon name="timetable" width={15} height={15} />
              {t('الجدول الدراسي')}
            </Link>
          )}
        </div>
      </div>
    </div>
  )
}

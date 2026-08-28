import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <div className="empty-state" style={{ paddingTop: 100 }}>
      <strong>الصفحة غير موجودة</strong>
      <span>تحقق من الرابط أو ارجع إلى لوحة التحكم.</span>
      <Link className="btn btn--primary" style={{ marginTop: 16 }} to="/">
        العودة للوحة التحكم
      </Link>
    </div>
  )
}

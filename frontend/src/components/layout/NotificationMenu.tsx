import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { NotificationsApi } from '@/api/endpoints'
import type { Notification } from '@/api/types'
import { Icon, type IconName } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

const COPY = {
  notifications: { ar: 'الإشعارات', en: 'Notifications' },
  markAllRead: { ar: 'تعليم الكل كمقروء', en: 'Mark all as read' },
  empty: { ar: 'لا توجد إشعارات حتى الآن', en: 'You have no notifications yet' },
  homeworkCreated: { ar: 'واجب جديد في {{subject}} لـ {{student}}', en: 'New {{subject}} homework for {{student}}' },
  homeworkUpdated: { ar: 'تم تغيير موعد واجب {{subject}} لـ {{student}}', en: '{{subject}} homework due date changed for {{student}}' },
  gradeCreated: { ar: 'تم نشر درجة جديدة في {{subject}} لـ {{student}}', en: 'A new {{subject}} grade was published for {{student}}' },
  gradeUpdated: { ar: 'تم تحديث درجة {{subject}} لـ {{student}}', en: '{{subject}} grade was updated for {{student}}' },
  examCreated: { ar: 'تمت جدولة اختبار {{subject}} في {{date}} لـ {{student}}', en: '{{subject}} exam scheduled for {{student}} on {{date}}' },
  examUpdated: { ar: 'تم تغيير موعد اختبار {{subject}} لـ {{student}}', en: '{{subject}} exam date changed for {{student}}' },
  timetableGuardian: { ar: 'تم تحديث جدول {{students}}', en: '{{students}}’ timetable was updated' },
  timetableTeacher: { ar: 'تم تحديث جدولك التدريسي', en: 'Your teaching timetable was updated' },
} as const

function interpolate(template: string, values: Record<string, string>) {
  return template.replace(/{{(\w+)}}/g, (_, key: string) => values[key] ?? '')
}

function relativeTime(value: string, language: 'ar' | 'en') {
  const seconds = Math.round((new Date(value).getTime() - Date.now()) / 1000)
  const ranges: [number, Intl.RelativeTimeFormatUnit][] = [
    [60, 'second'],
    [60, 'minute'],
    [24, 'hour'],
    [7, 'day'],
    [4.34524, 'week'],
    [12, 'month'],
    [Number.POSITIVE_INFINITY, 'year'],
  ]
  let duration = seconds
  let unit: Intl.RelativeTimeFormatUnit = 'second'
  for (const [amount, candidate] of ranges) {
    unit = candidate
    if (Math.abs(duration) < amount) break
    duration /= amount
  }
  return new Intl.RelativeTimeFormat(language === 'ar' ? 'ar' : 'en', { numeric: 'auto' }).format(
    Math.round(duration), unit,
  )
}

function notificationCopy(notification: Notification, language: 'ar' | 'en') {
  const payload = notification.payload
  const value = (key: string) => String(payload[key] ?? '')
  const values = {
    subject: value('subject_name'),
    student: value('student_name'),
    date: value('exam_date'),
    students: Array.isArray(payload.student_names) ? payload.student_names.join('، ') : '',
  }
  let copyKey: keyof typeof COPY
  switch (notification.type) {
    case 'HOMEWORK_CREATED': copyKey = 'homeworkCreated'; break
    case 'HOMEWORK_UPDATED': copyKey = 'homeworkUpdated'; break
    case 'STUDENT_GRADE_CREATED': copyKey = 'gradeCreated'; break
    case 'STUDENT_GRADE_UPDATED': copyKey = 'gradeUpdated'; break
    case 'EXAM_CREATED': copyKey = 'examCreated'; break
    case 'EXAM_UPDATED': copyKey = 'examUpdated'; break
    case 'TIMETABLE_CHANGED': copyKey = payload.audience === 'teacher' ? 'timetableTeacher' : 'timetableGuardian'; break
  }
  return interpolate(COPY[copyKey][language], values)
}

function iconFor(type: Notification['type']): IconName {
  if (type.startsWith('HOMEWORK')) return 'homework'
  if (type.startsWith('STUDENT_GRADE')) return 'grading'
  if (type.startsWith('EXAM')) return 'exam'
  return 'timetable'
}

export function NotificationMenu() {
  const [open, setOpen] = useState(false)
  const [items, setItems] = useState<Notification[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const ref = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()
  const { language } = useLocale()
  const text = (key: keyof typeof COPY) => COPY[key][language]

  async function refreshCount() {
    const result = await NotificationsApi.unreadCount()
    setUnreadCount(result.count)
  }

  async function loadItems() {
    const result = await NotificationsApi.list({ page: 1, page_size: 12 })
    setItems(result.items)
  }

  useEffect(() => {
    const initialTimer = window.setTimeout(() => void refreshCount().catch(() => undefined), 0)
    const timer = window.setInterval(() => void refreshCount().catch(() => undefined), 60_000)
    return () => {
      window.clearTimeout(initialTimer)
      window.clearInterval(timer)
    }
  }, [])

  useEffect(() => {
    if (!open) return undefined
    const timer = window.setTimeout(() => void loadItems().catch(() => undefined), 0)
    return () => window.clearTimeout(timer)
  }, [open])

  useEffect(() => {
    function onClick(event: MouseEvent) {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  async function markAllRead() {
    await NotificationsApi.markAllRead()
    setItems((current) => current.map((item) => ({ ...item, read_at: item.read_at ?? new Date().toISOString() })))
    setUnreadCount(0)
  }

  async function openNotification(notification: Notification) {
    if (!notification.read_at) {
      await NotificationsApi.markRead(notification.notification_id)
      setItems((current) => current.map((item) => item.notification_id === notification.notification_id ? { ...item, read_at: new Date().toISOString() } : item))
      setUnreadCount((current) => Math.max(0, current - 1))
    }
    setOpen(false)
    if (notification.destination) navigate(notification.destination)
  }

  return (
    <div className="notification-menu" ref={ref}>
      <button
        className="topbar__notification icon-btn"
        type="button"
        onClick={() => setOpen((current) => !current)}
        aria-label={text('notifications')}
        aria-haspopup="dialog"
        aria-expanded={open}
      >
        <Icon name="bell" width={20} height={20} />
        {unreadCount > 0 && <span className="notification-badge">{unreadCount > 99 ? '99+' : unreadCount}</span>}
      </button>
      {open && (
        <section className="notification-panel" aria-label={text('notifications')}>
          <div className="notification-panel__header">
            <strong>{text('notifications')}</strong>
            {unreadCount > 0 && <button type="button" className="notification-panel__read-all" onClick={() => void markAllRead()}>{text('markAllRead')}</button>}
          </div>
          <div className="notification-panel__list">
            {items.length === 0 && <p className="notification-panel__empty">{text('empty')}</p>}
            {items.map((notification) => (
              <button
                key={notification.notification_id}
                type="button"
                className={`notification-item${notification.read_at ? '' : ' notification-item--unread'}`}
                onClick={() => void openNotification(notification)}
              >
                <span className="notification-item__icon"><Icon name={iconFor(notification.type)} width={17} height={17} /></span>
                <span className="notification-item__body">
                  <span className="notification-item__message">{notificationCopy(notification, language)}</span>
                  <time className="notification-item__time" dateTime={notification.created_at}>{relativeTime(notification.created_at, language)}</time>
                </span>
              </button>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

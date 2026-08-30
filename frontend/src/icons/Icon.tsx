import type { SVGProps } from 'react'

export type IconName =
  | 'dashboard'
  | 'students'
  | 'attendance'
  | 'classes'
  | 'subjects'
  | 'timetable'
  | 'homework'
  | 'grading'
  | 'exam'
  | 'users'
  | 'roles'
  | 'audit'
  | 'import'
  | 'logout'
  | 'chevron-down'
  | 'chevron-start'
  | 'plus'
  | 'search'
  | 'trash'
  | 'edit'
  | 'upload'
  | 'download'
  | 'check'
  | 'x'
  | 'clock'
  | 'guardian'
  | 'teacher'
  | 'key'
  | 'calendar'
  | 'more'
  | 'menu'
  | 'restore'
  | 'file'
  | 'check-circle'
  | 'alert'
  | 'info'
  | 'bell'
  | 'eye'
  | 'lock'

const paths: Record<IconName, string> = {
  dashboard: 'M4 4h7v7H4V4Zm9 0h7v4h-7V4Zm0 7h7v9h-7v-9ZM4 14h7v6H4v-6Z',
  students: 'M12 3 2 8l10 5 8-4v6M6 10.5V16c0 1.5 2.5 3 6 3s6-1.5 6-3v-5.5',
  attendance: 'M4 5h16v15H4V5Zm0 4h16M8 3v4M16 3v4M8 13.5l2.4 2.4L16 10.5',
  classes: 'M4 20V9l8-5 8 5v11M4 20h16M9 20v-6h6v6',
  subjects: 'M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3V4Zm0 0v13a3 3 0 0 0 3 3M9 8h6M9 11.5h6',
  timetable: 'M4 5h16v15H4V5Zm0 5h16M9 3v4M15 3v4M8 14h2M8 17h2M14 14h2M14 17h2',
  homework: 'M6 3h9l4 4v14H6V3Zm9 0v4h4M9 12h6M9 15.5h6M9 8.5h3',
  grading: 'M4 19V6a2 2 0 0 1 2-2h9l5 5v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2Zm4-5 3 3 6-6',
  exam: 'M6 3h9l4 4v14H6V3Zm9 0v4h4M9 12l2 2 4-4M9 16.5h6',
  users: 'M8 8.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM2.5 20c0-3.6 2.5-6 5.5-6s5.5 2.4 5.5 6M17 8.5a2.6 2.6 0 1 0 0-5.2M17.5 14c2.6 0 4.5 2.2 4.5 5.5',
  roles: 'M12 3 4 6v6c0 5 3.4 8.6 8 9.9 4.6-1.3 8-4.9 8-9.9V6l-8-3Zm0 5v9m-3.2-6.2 6.4 3.4m0-3.4-6.4 3.4',
  audit: 'M5 4h11l3 3v13H5V4Zm11 0v3h3M8 11h8M8 14.5h8M8 18h5',
  import: 'M12 3v12m0 0 4-4m-4 4-4-4M4 17v3h16v-3',
  logout: 'M9 4H5v16h4M15 8l4 4-4 4M9 12h10',
  'chevron-down': 'm6 9 6 6 6-6',
  'chevron-start': 'm15 6-6 6 6 6',
  plus: 'M12 5v14M5 12h14',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14ZM21 21l-4.3-4.3',
  trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6',
  edit: 'M4 20h4l11-11-4-4L4 16v4ZM14 5l4 4',
  upload: 'M12 20V8m0 0-4 4m4-4 4 4M5 20h14',
  download: 'M12 4v12m0 0-4-4m4 4 4-4M5 20h14',
  check: 'm5 12 5 5L20 7',
  x: 'M6 6l12 12M18 6 6 18',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 4v5.5l4 2',
  guardian: 'M12 3a9 9 0 0 0-9 9v4a2 2 0 0 0 2 2h1v-7H4.1M12 3a9 9 0 0 1 9 9v4a2 2 0 0 1-2 2h-1v-7h1.9M9.5 21h5',
  teacher: 'M4 19.5V6a2 2 0 0 1 2-2h13v13.5M4 19.5A2.5 2.5 0 0 1 6.5 17H19M9 8h6M9 11h4',
  key: 'M15.5 8.5a4 4 0 1 0-4 4h-.1L3 21l2 2 1.5-1.5L5 20l1.5-1.5M13 10l3 3',
  calendar: 'M4 5h16v15H4V5Zm0 5h16M8 3v4M16 3v4',
  more: 'M5 12h.01M12 12h.01M19 12h.01',
  menu: 'M4 7h16M4 12h16M4 17h16',
  restore: 'M4 4v6h6M4.5 10a8 8 0 1 1 2.5 6.9',
  file: 'M7 3h7l4 4v14H7V3Zm7 0v4h4',
  'check-circle': 'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9Zm-13 0 3 3 5-6',
  alert: 'M12 3 2 20h20L12 3Zm0 7v4.5m0 3h.01',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 6v6m0-9h.01',
  bell: 'M6 10a6 6 0 1 1 12 0c0 4 1.5 5.5 1.5 5.5h-15S6 14 6 10Zm4.3 9a1.8 1.8 0 0 0 3.4 0',
  eye: 'M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Zm9.5 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  lock: 'M6 11V8a6 6 0 1 1 12 0v3M5 11h14v10H5V11Zm7 5v2',
}

export function Icon({ name, ...rest }: { name: IconName } & SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" {...rest}>
      <path d={paths[name]} />
    </svg>
  )
}

import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'

import { extractApiError } from '@/api/client'
import { ClassesApi, ClassSubjectsApi } from '@/api/endpoints'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { loadSubjectOptions, loadTeacherOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

type Tab = 'roster' | 'subjects'

export function ClassDetailPage() {
  const { classId } = useParams()
  const id = Number(classId)
  const navigate = useNavigate()
  const [tab, setTab] = useState<Tab>('roster')

  const classQuery = useQuery({ queryKey: ['class', id], queryFn: () => ClassesApi.get(id) })

  return (
    <div>
      <button className="btn btn--ghost btn--sm" onClick={() => navigate('/classes')} style={{ marginBottom: 12 }}>
        <Icon name="chevron-start" width={14} height={14} />
        رجوع لقائمة الفصول
      </button>

      <PageHeader title={classQuery.data?.name ?? '...'} subtitle={`المستوى الدراسي ${classQuery.data?.grade_level ?? ''}`} />

      <div className="tabs">
        <button className={`tab${tab === 'roster' ? ' active' : ''}`} onClick={() => setTab('roster')}>
          الطلاب المسجّلون
        </button>
        <button className={`tab${tab === 'subjects' ? ' active' : ''}`} onClick={() => setTab('subjects')}>
          المواد والمعلمون
        </button>
      </div>

      {tab === 'roster' && <RosterTab classId={id} />}
      {tab === 'subjects' && <ClassSubjectsTab classId={id} />}
    </div>
  )
}

function RosterTab({ classId }: { classId: number }) {
  const navigate = useNavigate()
  const query = useQuery({ queryKey: ['class-students', classId], queryFn: () => ClassesApi.students(classId) })

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>اسم الطالب</th>
            <th>الجنس</th>
          </tr>
        </thead>
        <tbody>
          {query.data?.map((s) => (
            <tr key={s.student_id} className="clickable" onClick={() => navigate(`/students/${s.student_id}`)}>
              <td>
                <strong>{s.name}</strong>
              </td>
              <td>{s.gender === 'MALE' ? 'ذكر' : 'أنثى'}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {query.isLoading && (
        <div className="loading-row">
          <span className="spinner" />
        </div>
      )}
      {query.data?.length === 0 && <div className="empty-state">لا يوجد طلاب مسجّلون في هذا الفصل بعد</div>}
    </div>
  )
}

function ClassSubjectsTab({ classId }: { classId: number }) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [subject, setSubject] = useState<SearchOption | null>(null)
  const [teacher, setTeacher] = useState<SearchOption | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [newTeacher, setNewTeacher] = useState<SearchOption | null>(null)

  const query = useQuery({
    queryKey: ['class-subjects', classId],
    queryFn: () => ClassSubjectsApi.list({ class_id: classId, page_size: 100 }),
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['class-subjects', classId] })

  const createMutation = useMutation({
    mutationFn: () => ClassSubjectsApi.create({ class_id: classId, subject_id: subject!.value, teacher_id: teacher!.value }),
    onSuccess: () => {
      invalidate()
      setSubject(null)
      setTeacher(null)
      push('تم ربط المادة بالمعلم', 'success')
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  const updateMutation = useMutation({
    mutationFn: (data: { id: number; teacherId: number }) =>
      ClassSubjectsApi.update(data.id, { teacher_id: data.teacherId }),
    onSuccess: () => {
      invalidate()
      push('تم تحديث المعلم المسؤول', 'success')
      setEditingId(null)
      setNewTeacher(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const removeMutation = useMutation({
    mutationFn: (id: number) => ClassSubjectsApi.remove(id),
    onSuccess: () => invalidate(),
  })

  const canManage = isAdmin || can('classes.manage')
  const { subjectName, teacherName } = useDirectory()

  return (
    <div className="card">
      {canManage && (
        <div className="table-toolbar" style={{ gap: 10, flexWrap: 'wrap' }}>
          <div style={{ width: 220 }}>
            <SearchSelect value={subject} onChange={setSubject} loadOptions={loadSubjectOptions} placeholder="المادة الدراسية" />
          </div>
          <div style={{ width: 220 }}>
            <SearchSelect value={teacher} onChange={setTeacher} loadOptions={loadTeacherOptions} placeholder="المعلم المسؤول" />
          </div>
          <button
            className="btn btn--primary btn--sm"
            disabled={!subject || !teacher || createMutation.isPending}
            onClick={() => {
              if (!subject || !teacher) return
              setError(null)
              createMutation.mutate()
            }}
          >
            ربط
          </button>
          {error && <span className="error">{error}</span>}
        </div>
      )}
      <div className="card__body">
        {query.data?.items?.length === 0 && <p className="muted">لا توجد مواد مرتبطة بهذا الفصل بعد.</p>}
        <ul className="stack-sm">
          {(query.data?.items ?? []).map((cs) =>
            editingId === cs.class_subject_id ? (
              <li key={cs.class_subject_id} style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span className="muted">{subjectName(cs.subject_id)} —</span>
                  <div style={{ width: 200 }}>
                    <SearchSelect value={newTeacher} onChange={setNewTeacher} loadOptions={loadTeacherOptions} placeholder="اختر المعلم الجديد" />
                  </div>
                  <button
                    className="btn btn--primary btn--sm"
                    disabled={!newTeacher || updateMutation.isPending}
                    onClick={() => newTeacher && updateMutation.mutate({ id: cs.class_subject_id, teacherId: newTeacher.value })}
                  >
                    حفظ
                  </button>
                  <button className="btn btn--ghost btn--sm" onClick={() => { setEditingId(null); setNewTeacher(null) }}>
                    إلغاء
                  </button>
                </div>
              </li>
            ) : (
              <li key={cs.class_subject_id} className="flex-between" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                <span>
                  {subjectName(cs.subject_id)} — {teacherName(cs.teacher_id)}
                </span>
                {canManage && (
                  <div style={{ display: 'flex', gap: 4 }}>
                    <button className="icon-btn" title="تغيير المعلم" onClick={() => setEditingId(cs.class_subject_id)}>
                      <Icon name="edit" width={14} height={14} />
                    </button>
                    <button className="icon-btn" title="إلغاء الربط" onClick={() => removeMutation.mutate(cs.class_subject_id)}>
                      <Icon name="trash" width={14} height={14} className="text-danger" />
                    </button>
                  </div>
                )}
              </li>
            ),
          )}
        </ul>
      </div>
    </div>
  )
}

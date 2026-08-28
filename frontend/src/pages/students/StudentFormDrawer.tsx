import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { StudentsApi, type StudentCreatePayload } from '@/api/endpoints'
import type { Gender } from '@/api/types'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { loadClassOptions, loadGuardianOptions } from '@/lib/pickers'

export function StudentFormDrawer({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient()
  const { push } = useToast()
  const [guardian, setGuardian] = useState<SearchOption | null>(null)
  const [initialClass, setInitialClass] = useState<SearchOption | null>(null)
  const [name, setName] = useState('')
  const [gender, setGender] = useState<Gender>('MALE')
  const [dob, setDob] = useState('')
  const [address, setAddress] = useState('')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: (payload: StudentCreatePayload) => StudentsApi.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['students'] })
      push('تم تسجيل الطالب بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  function onSubmit() {
    setError(null)
    if (!guardian) {
      setError('يجب اختيار ولي الأمر')
      return
    }
    if (!name.trim() || !dob) {
      setError('يجب إدخال الاسم وتاريخ الميلاد')
      return
    }
    mutation.mutate({
      guardian_id: guardian.value,
      name: name.trim(),
      gender,
      date_of_birth: dob,
      address: address.trim() || null,
      initial_class_id: initialClass?.value ?? null,
    })
  }

  return (
    <Drawer
      title="تسجيل طالب جديد"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={onSubmit} disabled={mutation.isPending}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ وتسجيل'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}

      <Field label="الاسم الكامل">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="اسم الطالب الرباعي" />
      </Field>

      <div className="form-grid">
        <Field label="الجنس">
          <select className="input" value={gender} onChange={(e) => setGender(e.target.value as Gender)}>
            <option value="MALE">ذكر</option>
            <option value="FEMALE">أنثى</option>
          </select>
        </Field>
        <Field label="تاريخ الميلاد">
          <input
            className="input"
            type="date"
            max={new Date().toISOString().slice(0, 10)}
            value={dob}
            onChange={(e) => setDob(e.target.value)}
          />
        </Field>
      </div>

      <Field label="ولي الأمر">
        <SearchSelect value={guardian} onChange={setGuardian} loadOptions={loadGuardianOptions} placeholder="اختر ولي الأمر" />
      </Field>

      <Field label="العنوان" hint="اختياري">
        <input className="input" value={address} onChange={(e) => setAddress(e.target.value)} />
      </Field>

      <Field label="تسجيل مباشر في فصل" hint="اختياري — يمكن التسجيل لاحقاً">
        <SearchSelect value={initialClass} onChange={setInitialClass} loadOptions={loadClassOptions} placeholder="اختر الفصل" />
      </Field>
    </Drawer>
  )
}

import { useState } from 'react'

import { extractApiError } from '@/api/client'
import { AttachmentsApi } from '@/api/endpoints'
import type { Attachment } from '@/api/types'
import { Icon } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

import { useToast } from './Toast'

export function AttachmentDownloadButton({ attachment }: { attachment: Attachment }) {
  const { push } = useToast()
  const { t } = useLocale()
  const [downloading, setDownloading] = useState(false)

  async function download() {
    setDownloading(true)
    try {
      const response = await AttachmentsApi.content(attachment.attachment_id)
      const url = URL.createObjectURL(response.data as Blob)
      const link = document.createElement('a')
      link.href = url
      link.download = attachment.original_name
      link.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      push(extractApiError(error).message, 'danger')
    } finally {
      setDownloading(false)
    }
  }

  return (
    <button
      className="btn btn--ghost btn--sm"
      disabled={downloading}
      onClick={(event) => {
        event.stopPropagation()
        download()
      }}
    >
      <Icon name="download" width={14} height={14} />
      {t('تنزيل')}
    </button>
  )
}

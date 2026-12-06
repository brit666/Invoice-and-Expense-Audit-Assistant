import { useState } from 'react'
import { api, waitJob, jobFailed } from '../api.js'
import FieldEditor from './FieldEditor.jsx'

// Employee flow: file -> POST /uploads -> POST /p03/invoice-extractions -> poll job -> field editor.
export default function Upload({ onDone }) {
  const [stage, setStage] = useState('idle') // idle | working | error | ready
  const [message, setMessage] = useState('')
  const [ids, setIds] = useState(null) // { documentId, invoiceId }

  async function onFile(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setStage('working')
    try {
      setMessage('Uploading…')
      const form = new FormData()
      form.append('file', file)
      const { document_id } = await api('/uploads', { method: 'POST', form })

      setMessage('Extracting fields…')
      const { job_id } = await api('/p03/invoice-extractions', { method: 'POST', body: { document_id } })
      const job = await waitJob(job_id)
      if (jobFailed(job)) throw new Error(`Extraction failed${job.error_code ? ` (${job.error_code})` : ''}`)
      if (!job.output_ref) throw new Error('Extraction finished without an invoice id')

      setIds({ documentId: document_id, invoiceId: job.output_ref })
      setStage('ready')
    } catch (err) {
      setMessage(err.message)
      setStage('error')
    }
  }

  if (stage === 'ready' && ids) {
    return <FieldEditor documentId={ids.documentId} invoiceId={ids.invoiceId} onDone={onDone} />
  }

  return (
    <section className="card">
      <h2>Upload invoice</h2>
      <p>PDF, PNG or JPG, up to 10 MB.</p>
      <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={onFile} disabled={stage === 'working'} />
      {message && <p className={stage === 'error' ? 'error' : ''}>{message}</p>}
    </section>
  )
}

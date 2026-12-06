import { useEffect, useState } from 'react'
import { api, apiBlob, waitJob, jobFailed } from '../api.js'

const FIELDS = [
  { key: 'vendor', label: 'Vendor' },
  { key: 'invoice_no', label: 'Invoice no.' },
  { key: 'total', label: 'Total' },
  { key: 'issued_on', label: 'Issued on' },
]

// Accepts either inv.fields[key] = {value, confidence, source, bbox} or flat inv[key].
function fieldInfo(inv, key) {
  const f = inv?.fields?.[key] ?? {}
  return {
    value: f.value ?? inv?.[key] ?? '',
    confidence: f.conf ?? f.confidence,
    source: f.source,
    bbox: f.bbox, // normalized [x0, y0, x1, y1] in 0..1
  }
}

export default function FieldEditor({ documentId, invoiceId, onDone }) {
  const [inv, setInv] = useState(null)
  const [edits, setEdits] = useState({})
  const [focusKey, setFocusKey] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [message, setMessage] = useState('')
  const [isError, setIsError] = useState(false)
  const [busy, setBusy] = useState(false)
  const [claimId, setClaimId] = useState(null)

  function applyInvoice(data) {
    setInv(data)
    setEdits(Object.fromEntries(FIELDS.map(({ key }) => [key, String(fieldInfo(data, key).value ?? '')])))
  }

  function fail(text) {
    setMessage(text)
    setIsError(true)
  }

  function ok(text) {
    setMessage(text)
    setIsError(false)
  }

  useEffect(() => {
    api(`/p03/invoices/${invoiceId}`).then(applyInvoice).catch((e) => fail(e.message))
  }, [invoiceId])

  useEffect(() => {
    let url
    apiBlob(`/uploads/${documentId}/preview`)
      .then((blob) => {
        url = URL.createObjectURL(blob)
        setPreviewUrl(url)
      })
      .catch((e) => fail(`Preview failed: ${e.message}`))
    return () => url && URL.revokeObjectURL(url)
  }, [documentId])

  const dirtyKeys = inv
    ? FIELDS.filter(({ key }) => edits[key] !== String(fieldInfo(inv, key).value ?? '')).map(({ key }) => key)
    : []
  const dirty = dirtyKeys.length > 0

  async function save() {
    if (!dirty) {
      ok('No changes to save.')
      return true
    }
    setBusy(true)
    try {
      const body = { expected_version: inv.version }
      for (const key of dirtyKeys) body[key] = edits[key]
      const updated = await api(`/p03/invoices/${invoiceId}`, { method: 'PATCH', body })
      applyInvoice(updated)
      ok('Saved.')
      return true
    } catch (e) {
      if (e.status === 409) {
        fail('This invoice was changed elsewhere. Reloaded the latest version; please re-apply your edits.')
        const latest = await api(`/p03/invoices/${invoiceId}`)
        applyInvoice(latest)
      } else {
        fail(e.message)
      }
      return false
    } finally {
      setBusy(false)
    }
  }

  async function submit() {
    if (dirty) {
      fail('Save your changes before submitting.')
      return
    }
    setBusy(true)
    try {
      setMessage('Submitting claim…')
      const claim = await api('/p03/claims', { method: 'POST', body: { invoice_id: invoiceId } })
      setClaimId(claim.id)
      setMessage('Running duplicate scan…')
      const { job_id } = await api('/p03/duplicate-scans', { method: 'POST', body: { claim_id: claim.id } })
      const job = await waitJob(job_id)
      if (jobFailed(job)) throw new Error(`Duplicate scan failed${job.error_code ? ` (${job.error_code})` : ''}`)
      ok('Claim submitted and scanned.')
      onDone?.()
    } catch (e) {
      fail(e.message)
    } finally {
      setBusy(false)
    }
  }

  const focusBox = focusKey && inv ? fieldInfo(inv, focusKey).bbox : null

  return (
    <div className="editor" style={{ display: 'flex', gap: 24, alignItems: 'flex-start' }}>
      <div style={{ flex: '1 1 55%', position: 'relative', display: 'inline-block' }}>
        {previewUrl ? (
          <div style={{ position: 'relative', display: 'inline-block', width: '100%' }}>
            <img src={previewUrl} alt="Invoice preview" style={{ width: '100%', display: 'block' }} />
            {Array.isArray(focusBox) && focusBox.length === 4 && (
              <div
                style={{
                  position: 'absolute',
                  left: `${focusBox[0] * 100}%`,
                  top: `${focusBox[1] * 100}%`,
                  width: `${(focusBox[2] - focusBox[0]) * 100}%`,
                  height: `${(focusBox[3] - focusBox[1]) * 100}%`,
                  border: '2px solid #e53935',
                  background: 'rgba(229,57,53,0.12)',
                  pointerEvents: 'none',
                }}
              />
            )}
          </div>
        ) : (
          <p>Loading preview…</p>
        )}
      </div>

      <div style={{ flex: '1 1 45%' }}>
        <h2>Check invoice fields</h2>
        {FIELDS.map(({ key, label }) => {
          const info = inv ? fieldInfo(inv, key) : {}
          const pct = typeof info.confidence === 'number' ? `${Math.round(info.confidence * 100)}%` : '—'
          return (
            <label key={key} style={{ display: 'block', marginBottom: 12 }}>
              <div>
                {label} <small>confidence {pct}</small> <small>source: {info.source ?? '—'}</small>
              </div>
              <input
                value={edits[key] ?? ''}
                onFocus={() => setFocusKey(key)}
                onChange={(e) => setEdits({ ...edits, [key]: e.target.value })}
                disabled={!inv || busy}
                style={{ width: '100%', padding: 6 }}
              />
            </label>
          )
        })}

        <div style={{ display: 'flex', gap: 8, marginTop: 16 }}>
          <button onClick={save} disabled={!inv || busy}>Save</button>
          <button onClick={submit} disabled={!inv || busy || dirty}>Submit claim</button>
        </div>

        {message && <p className={isError ? 'error' : ''} style={{ marginTop: 12 }}>{message}</p>}
        {claimId && <p><small>Claim #{claimId}</small></p>}
      </div>
    </div>
  )
}

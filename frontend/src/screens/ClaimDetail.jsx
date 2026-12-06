import { useEffect, useState } from 'react'
import { api, apiBlob } from '../api.js'

const SEVERITY_ORDER = ['critical', 'high', 'warn', 'medium', 'low', 'info']

// Reviewer decides on `scanned`; approver decides on `forwarded`.
const ACTIONS = {
  reviewer: { scanned: [['forward', 'Forward'], ['reject', 'Reject']] },
  approver: { forwarded: [['approve', 'Approve'], ['reject', 'Reject']] },
}

function friendlyError(e) {
  if (e.status === 403)
    return "You can't decide on this claim. You may have submitted it yourself, or your role can't act on its current state."
  if (e.status === 409) return 'This claim changed since you opened it. Reload to see the latest version.'
  return e.message
}

function Evidence({ evidence }) {
  if (!evidence || typeof evidence !== 'object') return null
  const { other_claim_id, duplicate_of_claim_id, matched_checks, ...rest } = evidence
  const otherId = other_claim_id ?? duplicate_of_claim_id
  const matched = matched_checks
  return (
    <ul className="evidence">
      {otherId != null && <li>Other claim: #{otherId}</li>}
      {matched != null && (
        <li>Matched checks: {Array.isArray(matched) ? matched.join(', ') : String(matched)}</li>
      )}
      {Object.entries(rest).map(([k, v]) => (
        <li key={k}>
          {k}: {typeof v === 'object' ? JSON.stringify(v) : String(v)}
        </li>
      ))}
    </ul>
  )
}

export default function ClaimDetail({ claimId, user, onBack }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [decideError, setDecideError] = useState('')
  const [stale, setStale] = useState(false)
  const [notice, setNotice] = useState('')

  const claim = data ? data.claim ?? data : null
  const invoice = claim ? claim.invoice ?? data.invoice ?? {} : {}
  const findings = claim ? claim.findings ?? data.findings ?? [] : []
  const docId = invoice.document_id ?? invoice.id

  useEffect(() => {
    let cancelled = false
    api(`/p03/claims/${claimId}`)
      .then((d) => { if (!cancelled) { setError(''); setData(d) } })
      .catch((e) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [claimId, reloadKey])

  useEffect(() => {
    if (!docId) return
    let cancelled = false
    let url = null
    apiBlob(`/uploads/${docId}/preview`)
      .then((blob) => {
        if (cancelled) return
        url = URL.createObjectURL(blob)
        setPreviewUrl(url)
      })
      .catch(() => {})
    return () => {
      cancelled = true
      if (url) URL.revokeObjectURL(url)
      setPreviewUrl(null)
    }
  }, [docId])

  function reload() {
    setStale(false)
    setDecideError('')
    setReloadKey((k) => k + 1)
  }

  async function decide(decision) {
    const trimmed = reason.trim()
    if (!trimmed) {
      setDecideError('A reason is required.')
      return
    }
    setBusy(true)
    setDecideError('')
    setStale(false)
    setNotice('')
    try {
      await api('/reviews', {
        method: 'POST',
        body: { resource_id: claimId, expected_version: claim.version, decision, reason: trimmed },
      })
      setReason('')
      setNotice(`Decision "${decision}" recorded.`)
      setReloadKey((k) => k + 1)
    } catch (e) {
      if (e.status === 409) setStale(true)
      setDecideError(friendlyError(e))
    } finally {
      setBusy(false)
    }
  }

  if (error)
    return (
      <section className="card">
        <button onClick={onBack}>← Back</button>
        <p className="error">{error}</p>
      </section>
    )
  if (!claim) return <p>Loading claim…</p>

  const groups = {}
  for (const f of findings) {
    const sev = String(f.severity || 'info').toLowerCase()
    ;(groups[sev] ??= []).push(f)
  }
  const severities = [
    ...SEVERITY_ORDER.filter((s) => groups[s]),
    ...Object.keys(groups).filter((s) => !SEVERITY_ORDER.includes(s)),
  ]

  const actions = ACTIONS[user.role]?.[claim.status] ?? []

  return (
    <section className="card">
      <button onClick={onBack}>← Back</button>
      <h2>Claim #{claim.id ?? claimId}</h2>
      <p>
        Status: <strong>{claim.status}</strong> · Version: {claim.version}
      </p>

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 1fr)', gap: 16 }}>
        <div>
          {previewUrl ? (
            <img src={previewUrl} alt="Invoice preview" style={{ maxWidth: '100%' }} />
          ) : (
            <p><em>No preview available.</em></p>
          )}
        </div>

        <div>
          <h3>Invoice</h3>
          <dl>
            <dt>Vendor</dt><dd>{invoice.vendor ?? ''}</dd>
            <dt>Invoice no.</dt><dd>{invoice.invoice_no ?? ''}</dd>
            <dt>Total</dt><dd>{invoice.total ?? ''}</dd>
            <dt>Issued on</dt><dd>{invoice.issued_on ?? ''}</dd>
          </dl>

          <h3>Findings</h3>
          {findings.length === 0 && <p><em>No findings.</em></p>}
          {severities.map((sev) => (
            <div key={sev}>
              <h4 style={{ textTransform: 'capitalize' }}>{sev}</h4>
              <ul>
                {groups[sev].map((f, i) => (
                  <li key={f.id ?? i}>
                    <strong>{f.code ?? f.rule ?? f.type ?? 'finding'}</strong>
                    {f.message || f.summary ? `: ${f.message ?? f.summary}` : ''}
                    <Evidence evidence={f.evidence} />
                  </li>
                ))}
              </ul>
            </div>
          ))}

          {actions.length > 0 && (
            <div className="decision">
              <h3>Decision</h3>
              <label>
                Reason (required)
                <textarea
                  rows={3}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  style={{ display: 'block', width: '100%' }}
                />
              </label>
              <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
                {actions.map(([d, label]) => (
                  <button key={d} disabled={busy || !reason.trim()} onClick={() => decide(d)}>
                    {label}
                  </button>
                ))}
              </div>
              {decideError && <p className="error">{decideError}</p>}
              {stale && <button onClick={reload}>Reload claim</button>}
            </div>
          )}
          {actions.length === 0 && user.role !== 'employee' && (
            <p><em>No decision needed from you in state "{claim.status}".</em></p>
          )}
          {notice && <p>{notice}</p>}
        </div>
      </div>
    </section>
  )
}

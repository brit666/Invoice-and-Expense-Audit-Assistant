import { useState } from 'react'
import { apiBlob } from '../api.js'

// Approver only: downloads approved claims as CSV using the auth header (fetch -> blob -> download).
export default function Export() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function download() {
    setBusy(true)
    setError('')
    try {
      const blob = await apiBlob('/exports/approved.csv')
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'approved.csv'
      document.body.appendChild(a)
      a.click()
      a.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) {
      setError(e.status === 403 ? 'Only approvers can export.' : e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card">
      <h2>Export</h2>
      <p>Download all approved claims as CSV.</p>
      <button onClick={download} disabled={busy}>
        {busy ? 'Preparing…' : 'Download approved.csv'}
      </button>
      {error && <p className="error">{error}</p>}
    </section>
  )
}

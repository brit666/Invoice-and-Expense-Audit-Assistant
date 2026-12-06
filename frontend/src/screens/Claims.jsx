import { useEffect, useState } from 'react'
import { api } from '../api.js'

// Claims list (employee: own claims; reviewer/approver: all). Row click opens a detail placeholder.
export default function Claims() {
  const [claims, setClaims] = useState(null)
  const [error, setError] = useState('')
  const [open, setOpen] = useState(null)

  useEffect(() => {
    api('/p03/claims')
      .then((data) => setClaims(Array.isArray(data) ? data : data.items ?? []))
      .catch((e) => setError(e.message))
  }, [])

  if (open) {
    return (
      <section className="card">
        <button onClick={() => setOpen(null)}>← Back</button>
        <h2>Claim #{open.id}</h2>
        <p>Status: {open.status}</p>
        <p><em>Claim detail arrives in Phase 5.</em></p>
      </section>
    )
  }

  if (error) return <p className="error">{error}</p>
  if (!claims) return <p>Loading claims…</p>
  if (claims.length === 0) return <p>No claims yet.</p>

  return (
    <table>
      <thead>
        <tr>
          <th>Vendor</th>
          <th>Total</th>
          <th>Date</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {claims.map((c) => (
          <tr key={c.id} onClick={() => setOpen(c)} style={{ cursor: 'pointer' }}>
            <td>{c.vendor ?? c.invoice?.vendor ?? ''}</td>
            <td>{c.total ?? c.invoice?.total ?? ''}</td>
            <td>{c.issued_on ?? c.invoice?.issued_on ?? ''}</td>
            <td>{c.status}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

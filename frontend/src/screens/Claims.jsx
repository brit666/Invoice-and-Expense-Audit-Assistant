import { useEffect, useState } from 'react'
import { api } from '../api.js'
import ClaimDetail from './ClaimDetail.jsx'

// Claims list (employee: own claims; reviewer/approver: all). Row click opens ClaimDetail.
// The list reloads whenever we return from detail, so statuses are fresh after a decision.
export default function Claims({ user }) {
  const [claims, setClaims] = useState(null)
  const [error, setError] = useState('')
  const [openId, setOpenId] = useState(null)

  useEffect(() => {
    if (openId !== null) return
    setClaims(null)
    setError('')
    api('/p03/claims')
      .then((data) => setClaims(Array.isArray(data) ? data : data.items ?? []))
      .catch((e) => setError(e.message))
  }, [openId])

  if (openId !== null)
    return <ClaimDetail claimId={openId} user={user} onBack={() => setOpenId(null)} />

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
          <tr key={c.id} onClick={() => setOpenId(c.id)} style={{ cursor: 'pointer' }}>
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

import { useEffect, useState } from 'react'
import { api, getToken, setToken } from './api.js'
import Login from './screens/Login.jsx'
import Upload from './screens/Upload.jsx'
import Claims from './screens/Claims.jsx'
import Export from './screens/Export.jsx'

const TABS = {
  employee: ['Upload', 'My Claims'],
  reviewer: ['Claims', 'Review'],
  approver: ['Claims', 'Approval', 'Export'],
}

export default function App() {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(!getToken())
  const [tab, setTab] = useState(null)

  useEffect(() => {
    if (getToken()) api('/auth/me').then(setUser).catch(() => setToken(null)).finally(() => setReady(true))
  }, [])

  if (!ready) return null
  if (!user) return <Login onLogin={setUser} />

  const tabs = TABS[user.role]
  const active = tab || tabs[0]
  return (
    <>
      <nav>
        {tabs.map((t) => (
          <button key={t} className={t === active ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>
        ))}
        <span className="spacer" />
        <span className="who">{user.name} ({user.role})</span>
        <button onClick={() => { setToken(null); setUser(null); setTab(null) }}>Logout</button>
      </nav>
      <main>
        {active === 'Upload' && <Upload onDone={() => setTab('My Claims')} />}
        {(active === 'My Claims' || active === 'Claims') && <Claims user={user} />}
        {active === 'Export' && <Export />}
        {!['Upload', 'My Claims', 'Claims', 'Export'].includes(active) && <p>{active} (placeholder)</p>}
      </main>
    </>
  )
}

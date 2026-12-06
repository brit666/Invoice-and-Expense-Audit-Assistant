import { useState } from 'react'
import { api, setToken } from '../api.js'

export default function Login({ onLogin }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    try {
      const { token, user } = await api('/auth/login', { method: 'POST', body: { email, password } })
      setToken(token)
      onLogin(user)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <form className="login" onSubmit={submit}>
      <h2>Sign in</h2>
      <input placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
      <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
      <button type="submit">Login</button>
      {error && <div className="error">{error}</div>}
    </form>
  )
}

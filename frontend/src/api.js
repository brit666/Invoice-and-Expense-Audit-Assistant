let token = sessionStorage.getItem('token')

export function setToken(t) {
  token = t
  if (t) sessionStorage.setItem('token', t)
  else sessionStorage.removeItem('token')
}

export function getToken() {
  return token
}

export async function api(path, { method = 'GET', body, form } = {}) {
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  let payload
  if (form) payload = form
  else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  const res = await fetch(`/api/v1${path}`, { method, headers, body: payload })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw Object.assign(new Error(data.message || res.statusText), { status: res.status, code: data.code })
  return data
}

// Fetch a binary resource (e.g. preview.png) with the auth header; returns a Blob.
export async function apiBlob(path) {
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  const res = await fetch(`/api/v1${path}`, { headers })
  if (!res.ok) throw Object.assign(new Error(res.statusText), { status: res.status })
  return res.blob()
}

// Poll GET /jobs/{id} until it leaves the in-progress states; resolves with the final job.
export async function waitJob(jobId, intervalMs = 1000) {
  for (;;) {
    const job = await api(`/jobs/${jobId}`)
    if (!['queued', 'pending', 'running', 'processing'].includes(job.state)) return job
    await new Promise((r) => setTimeout(r, intervalMs))
  }
}

export function jobFailed(job) {
  return Boolean(job.error_code) || /fail|error/i.test(job.state || '')
}

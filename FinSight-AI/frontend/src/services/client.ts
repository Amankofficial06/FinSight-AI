const base = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')
export const apiBase = base
export const tokenKey = 'finsight-session'
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem(tokenKey)
  const timeout = AbortSignal.timeout(65000)
  const resp = await fetch(base + path, {
    ...init,
    headers: { Accept: 'application/json', ...(init.body ? {'Content-Type':'application/json'} : {}), ...(token ? {Authorization: 'Bearer ' + token}: {}), ...init.headers },
    signal: init.signal ? AbortSignal.any([init.signal, timeout]) : timeout,
    cache: 'no-store',
  })
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}))
    if (resp.status === 401 && token && !path.includes('/auth/login')) {
      localStorage.removeItem(tokenKey)
      window.dispatchEvent(new Event('finsight-auth'))
    }
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed (' + resp.status + ')')
  }
  return resp.json() as Promise<T>
}
export const post = <T,>(path: string, body: unknown) => request<T>(path, {method:'POST',body:JSON.stringify(body)})
export const remove = <T,>(path: string) => request<T>(path,{method:'DELETE'})
export const enc = encodeURIComponent

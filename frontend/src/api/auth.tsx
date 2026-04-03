import { createContext, useContext, useState, useCallback, ReactNode } from 'react'

const API_BASE = '/api'

interface AuthState {
  token: string | null
  user: { id: number; name: string; email: string } | null
}

interface AuthContextType extends AuthState {
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>(() => {
    const token = localStorage.getItem('ba_token')
    const userStr = localStorage.getItem('ba_user')
    return {
      token,
      user: userStr ? JSON.parse(userStr) : null,
    }
  })

  const login = useCallback(async (email: string, password: string) => {
    const form = new FormData()
    form.append('username', email)
    form.append('password', password)

    const res = await fetch(`${API_BASE}/auth/login`, { method: 'POST', body: form })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Login failed')
    }
    const data = await res.json()
    const token = data.access_token

    const meRes = await fetch(`${API_BASE}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!meRes.ok) throw new Error('Failed to load user profile')
    const me = await meRes.json()
    const user = { id: me.id, name: me.name, email: me.email }

    localStorage.setItem('ba_token', token)
    localStorage.setItem('ba_user', JSON.stringify(user))
    setState({ token, user })
  }, [])

  const register = useCallback(async (name: string, email: string, password: string) => {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, password }),
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Registration failed')
    }

    // Auto-login after registration
    await login(email, password)
  }, [login])

  const logout = useCallback(() => {
    localStorage.removeItem('ba_token')
    localStorage.removeItem('ba_user')
    setState({ token: null, user: null })
  }, [])

  return (
    <AuthContext.Provider value={{ ...state, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}

export function useApiHeaders() {
  const { token } = useAuth()
  return { Authorization: `Bearer ${token}` }
}

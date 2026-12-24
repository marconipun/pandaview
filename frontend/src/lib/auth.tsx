import { useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

import { api, tokenStore } from '@/lib/api'
import type { TokenResponse, User } from '@/lib/types'

interface AuthState {
  user: User | null
  /** True while the stored token is being checked on first load. */
  loading: boolean
  login: (email: string, password: string) => Promise<User>
  /** Start a session from a token the server already issued (e.g. after setting a password from an invite link). */
  startSession: (res: TokenResponse) => void
  logout: () => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(() => tokenStore.get() !== null)

  // On first load, turn a stored token back into a user (or drop it if it has expired).
  useEffect(() => {
    if (!tokenStore.get()) return
    api<User>('/auth/me')
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const res = await api<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    queryClient.clear()
    tokenStore.set(res.access_token)
    setUser(res.user)
    return res.user
  }, [queryClient])

  const startSession = useCallback((res: TokenResponse) => {
    queryClient.clear()
    tokenStore.set(res.access_token)
    setUser(res.user)
  }, [queryClient])

  const logout = useCallback(() => {
    tokenStore.clear()
    queryClient.clear()
    setUser(null)
  }, [queryClient])

  const value = useMemo(
    () => ({ user, loading, login, startSession, logout }),
    [user, loading, login, startSession, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}

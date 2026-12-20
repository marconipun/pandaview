export type Role = 'manager' | 'landlord' | 'trade'

export interface User {
  id: number
  email: string
  name: string
  role: Role
  phone: string | null
  trade_type: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface DemoAccount {
  role: Role
  email: string
  name: string
}

export const ROLE_LABELS: Record<Role, string> = {
  manager: 'Property manager',
  landlord: 'Landlord',
  trade: 'Tradesperson',
}

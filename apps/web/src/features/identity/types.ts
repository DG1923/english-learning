export interface IdentityConfig {
  enabled: boolean
  local_enabled?: boolean
  issuer?: string
  client_id?: string
  redirect_uri?: string
  allowed_origin?: string
  post_login_path?: string
  post_logout_path?: string
  session_ttl_seconds?: number
  cookie_name?: string
  cookie_secure?: boolean
  cookie_samesite?: string
}

export interface IdentitySession {
  enabled: boolean
  authenticated: boolean
  owner_id: string
  issuer: string
  subject: string
}

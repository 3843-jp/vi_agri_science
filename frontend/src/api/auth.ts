import { api } from './axios'
import type { LoginResponse, RegistrationData, User, Permission } from '../types'

export const authApi = {
  csrf: () => api.get('/auth/csrf/').then((r) => r.data.csrfToken),

  login: async (username: string, password: string) => {
    const csrfToken = await authApi.csrf()

    return api.post<LoginResponse>(
      '/auth/login/',
      { username, password },
      {
        headers: {
          'X-CSRFToken': csrfToken,
        },
      }
    ).then((r) => r.data)
  },

  me: () => api.get<User>('/auth/me/').then((r) => r.data),
  refresh: () => api.post<{ access: string }>('/auth/refresh/').then((r) => r.data),
  logout: () => api.post('/auth/logout/').then((r) => r.data),
  register: async (payload: RegistrationData) => {
    const csrfToken = await authApi.csrf()
    return api.post<LoginResponse>(
      '/auth/register/',
      payload,
      { headers: { 'X-CSRFToken': csrfToken } },
    ).then((r) => r.data)
  },
  requestPasswordReset: async (email: string) => {
    const csrfToken = await authApi.csrf()
    return api.post<{ detail: string }>(
      '/auth/password-reset/',
      { email },
      { headers: { 'X-CSRFToken': csrfToken } },
    ).then((r) => r.data)
  },
  confirmPasswordReset: async (uid: string, token: string, password: string, confirmPassword: string) => {
    const csrfToken = await authApi.csrf()
    return api.post<{ detail: string }>(
      '/auth/password-reset/confirm/',
      { uid, token, password, confirm_password: confirmPassword },
      { headers: { 'X-CSRFToken': csrfToken } },
    ).then((r) => r.data)
  },

  permissions: () => api.get<Permission[]>('/permissions/').then((r) => r.data),
}

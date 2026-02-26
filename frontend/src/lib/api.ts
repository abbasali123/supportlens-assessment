import type { Analytics, Category, Trace } from '../types'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })

  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(data.detail ?? `Request failed with status ${response.status}`)
  }

  return response.json() as Promise<T>
}

export function getTraces(category: Category | 'All'): Promise<Trace[]> {
  const q = category === 'All' ? '' : `?category=${encodeURIComponent(category)}`
  return request<Trace[]>(`/traces${q}`)
}

export function getAnalytics(): Promise<Analytics> {
  return request<Analytics>('/analytics')
}

export function sendChat(user_message: string): Promise<Trace> {
  return request<Trace>('/chat', {
    method: 'POST',
    body: JSON.stringify({ user_message }),
  })
}

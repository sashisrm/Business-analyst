const API_BASE = '/api'

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export interface Project {
  id: number
  name: string
  description?: string
  domain?: string
  created_at: string
  requirements_count?: number
  documents_count?: number
}

export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  agent_used?: string
  created_at?: string
}

export async function listProjects(token: string): Promise<Project[]> {
  return apiFetch('/projects', {}, token)
}

export async function createProject(
  token: string,
  data: { name: string; description?: string; domain?: string },
): Promise<Project> {
  return apiFetch('/projects', { method: 'POST', body: JSON.stringify(data) }, token)
}

export async function getProject(token: string, id: number): Promise<Project> {
  return apiFetch(`/projects/${id}`, {}, token)
}

export async function deleteProject(token: string, id: number): Promise<void> {
  await apiFetch(`/projects/${id}`, { method: 'DELETE' }, token)
}

export async function getChatHistory(token: string, projectId: number): Promise<ChatMessage[]> {
  return apiFetch(`/chat/${projectId}/history`, {}, token)
}

import { useState, useEffect, useRef, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useAuth } from '../api/auth'
import { getProject, getChatHistory, ChatMessage, Project as ProjectType } from '../api/client'
import ChatWindow from '../components/Chat/ChatWindow'
import Sidebar from '../components/Sidebar/Sidebar'
import { BrainCircuit, ArrowLeft, Menu, X } from 'lucide-react'

export default function Project() {
  const { id } = useParams<{ id: string }>()
  const { token } = useAuth()
  const navigate = useNavigate()
  const projectId = Number(id)

  const [project, setProject] = useState<ProjectType | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [loading, setLoading] = useState(true)
  const [refreshDocs, setRefreshDocs] = useState(0)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    if (!token || !projectId) return
    Promise.all([getProject(token, projectId), getChatHistory(token, projectId)])
      .then(([proj, history]) => {
        setProject(proj)
        setMessages(history)
      })
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [token, projectId])

  const sendMessage = useCallback(
    async (text: string) => {
      if (!text.trim() || !token) return

      const userMsg: ChatMessage = { id: Date.now(), role: 'user', content: text }
      const assistantMsg: ChatMessage = { id: Date.now() + 1, role: 'assistant', content: '' }
      setMessages((prev) => [...prev, userMsg, assistantMsg])

      abortRef.current?.abort()
      abortRef.current = new AbortController()

      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
          body: JSON.stringify({ project_id: projectId, message: text }),
          signal: abortRef.current.signal,
        })

        const reader = res.body!.getReader()
        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { value, done } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })

          const lines = buffer.split('\n')
          buffer = lines.pop() ?? ''

          for (const line of lines) {
            if (!line.startsWith('data: ')) continue
            try {
              const event = JSON.parse(line.slice(6))
              if (event.type === 'chunk') {
                setMessages((prev) => {
                  const updated = [...prev]
                  updated[updated.length - 1] = {
                    ...updated[updated.length - 1],
                    content: updated[updated.length - 1].content + event.content,
                  }
                  return updated
                })
              } else if (event.type === 'document_saved') {
                // Trigger sidebar document list refresh
                setRefreshDocs((n) => n + 1)
              }
            } catch {
              // skip malformed
            }
          }
        }
      } catch (err: unknown) {
        if (err instanceof Error && err.name !== 'AbortError') {
          setMessages((prev) => {
            const updated = [...prev]
            updated[updated.length - 1] = {
              ...updated[updated.length - 1],
              content: 'Error: Failed to get response. Please try again.',
            }
            return updated
          })
        }
      }
    },
    [token, projectId],
  )

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-950">
        <div className="text-gray-400">Loading project...</div>
      </div>
    )
  }

  if (!project) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-950">
        <div className="text-center">
          <p className="text-gray-400 mb-4">Project not found</p>
          <button onClick={() => navigate('/')} className="text-blue-400 hover:underline">
            Back to projects
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="h-screen flex flex-col bg-gray-950">
      {/* Top bar */}
      <header className="flex items-center gap-4 px-4 py-3 bg-gray-900 border-b border-gray-800 shrink-0">
        <button onClick={() => navigate('/')} className="text-gray-400 hover:text-white transition-colors">
          <ArrowLeft size={20} />
        </button>
        <BrainCircuit size={22} className="text-blue-500" />
        <div className="flex-1 min-w-0">
          <h1 className="font-semibold text-white truncate">{project.name}</h1>
          {project.domain && <p className="text-xs text-gray-500">{project.domain}</p>}
        </div>
        <button
          onClick={() => setSidebarOpen((v) => !v)}
          className="text-gray-400 hover:text-white transition-colors"
        >
          {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </header>

      {/* Body */}
      <div className="flex flex-1 overflow-hidden">
        <div className="flex-1 overflow-hidden">
          <ChatWindow messages={messages} onSend={sendMessage} />
        </div>
        {sidebarOpen && (
          <div className="w-72 shrink-0 border-l border-gray-800 overflow-y-auto">
            <Sidebar
              project={project}
              messageCount={messages.length}
              refreshDocs={refreshDocs}
            />
          </div>
        )}
      </div>
    </div>
  )
}

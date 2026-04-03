import { useState, useEffect } from 'react'
import { useAuth } from '../../api/auth'
import { BookOpen, Loader, Trash2, ChevronDown, ChevronUp } from 'lucide-react'

interface KnowledgeDoc {
  id: number
  filename: string
  chunk_count: number
  embedded_at: string
}

interface Stats {
  available: boolean
  chunks: number
  documents: KnowledgeDoc[]
}

interface Props {
  projectId: number
  refreshTrigger?: number
}

export default function KnowledgePanel({ projectId, refreshTrigger }: Props) {
  const { token } = useAuth()
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(false)
  const [expanded, setExpanded] = useState(false)

  useEffect(() => {
    loadStats()
  }, [projectId, token, refreshTrigger])

  async function loadStats() {
    if (!token) return
    setLoading(true)
    try {
      const res = await fetch(`/api/knowledge/${projectId}/knowledge/stats`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (res.ok) setStats(await res.json())
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  async function handleClearAll() {
    if (!token || !confirm('Clear all knowledge embeddings for this project?')) return
    await fetch(`/api/knowledge/${projectId}/knowledge`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` },
    })
    await loadStats()
  }

  const chunkCount = stats?.chunks ?? 0
  const docCount = stats?.documents?.length ?? 0

  return (
    <div className="mb-4">
      <div
        className="flex items-center justify-between cursor-pointer mb-2"
        onClick={() => setExpanded((v) => !v)}
      >
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-2">
          <BookOpen size={12} />
          Domain Knowledge
        </h2>
        <div className="flex items-center gap-2">
          {loading ? (
            <Loader size={12} className="text-gray-500 animate-spin" />
          ) : chunkCount > 0 ? (
            <span className="text-xs bg-blue-900/40 text-blue-300 border border-blue-800 px-1.5 py-0.5 rounded-full">
              {chunkCount} chunks
            </span>
          ) : (
            <span className="text-xs text-gray-600">empty</span>
          )}
          {expanded ? <ChevronUp size={13} className="text-gray-500" /> : <ChevronDown size={13} className="text-gray-500" />}
        </div>
      </div>

      {/* Summary when collapsed */}
      {!expanded && chunkCount > 0 && (
        <div className="px-3 py-2 bg-gray-900 border border-gray-800 rounded-xl">
          <p className="text-xs text-gray-400">
            {docCount} document{docCount !== 1 ? 's' : ''} · {chunkCount} chunks embedded
          </p>
          <p className="text-xs text-gray-600 mt-0.5">Upload PDFs/DOCX to add more</p>
        </div>
      )}

      {!expanded && chunkCount === 0 && (
        <p className="text-xs text-gray-600 italic px-1">
          Upload PDF/DOCX files to build domain knowledge for RAG.
        </p>
      )}

      {/* Expanded list */}
      {expanded && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
          {docCount === 0 ? (
            <p className="text-xs text-gray-500 italic">
              No documents embedded yet. Upload a PDF or DOCX in the Uploaded Files section above.
            </p>
          ) : (
            <>
              <div className="space-y-1.5 mb-3">
                {stats!.documents.map((doc) => (
                  <div key={doc.id} className="flex items-center gap-2 px-2 py-1.5 bg-gray-800 rounded-lg">
                    <BookOpen size={11} className="text-blue-400 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-xs text-gray-200 truncate">{doc.filename}</p>
                      <p className="text-xs text-gray-600">{doc.chunk_count} chunks</p>
                    </div>
                  </div>
                ))}
              </div>
              <button
                onClick={handleClearAll}
                className="flex items-center gap-1 text-xs text-gray-500 hover:text-red-400 transition-colors"
              >
                <Trash2 size={11} /> Clear all embeddings
              </button>
            </>
          )}
          <p className="mt-3 text-xs text-gray-600 leading-relaxed">
            Ask questions like: <span className="italic">"What does the uploaded policy say about data retention?"</span>
          </p>
        </div>
      )}
    </div>
  )
}

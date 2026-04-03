import { useState, useRef, useEffect, KeyboardEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Components } from 'react-markdown'
import { ChatMessage } from '../../api/client'
import MermaidRenderer from '../ProcessDiagram/MermaidRenderer'
import ChartRenderer from '../DataDashboard/ChartRenderer'
import { Send, BrainCircuit, User } from 'lucide-react'

interface Props {
  messages: ChatMessage[]
  onSend: (text: string) => void
}

const SUGGESTIONS = [
  'Help me elicit requirements for a new feature',
  'Generate a BRD for this project',
  'Create user stories for the login module',
  'Decompose the payment feature into epics',
  'Map the customer onboarding process as a swimlane diagram',
  'Draw a sequence diagram for the checkout flow',
  'Analyze the uploaded data and show key insights',
  'Create charts from the uploaded CSV file',
]

// Custom code block renderer — intercepts mermaid and chart-config blocks
const CodeBlock: Components['code'] = ({ className, children, ...props }) => {
  const match = /language-(\w[\w-]*)/.exec(className || '')
  const lang = match?.[1]
  const content = String(children).trim()
  const isBlock = !props.node?.position || true // treat all matched as block

  if (lang === 'mermaid') {
    return <MermaidRenderer code={content} />
  }
  if (lang === 'chart-config') {
    return <ChartRenderer config={content} />
  }

  return (
    <code
      className={
        lang
          ? 'block bg-gray-800 text-gray-200 text-xs font-mono p-4 rounded-lg overflow-x-auto my-2'
          : 'bg-gray-800 text-blue-300 px-1.5 py-0.5 rounded text-xs font-mono'
      }
      {...props}
    >
      {children}
    </code>
  )
}

const MD_COMPONENTS: Components = {
  code: CodeBlock,
  pre: ({ children }) => <>{children}</>,
}

export default function ChatWindow({ messages, onSend }: Props) {
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const isStreaming =
    messages.length > 0 &&
    messages[messages.length - 1].role === 'assistant' &&
    messages[messages.length - 1].content === ''

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function handleSend() {
    const text = input.trim()
    if (!text) return
    setInput('')
    onSend(text)
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  function handleInput() {
    const ta = textareaRef.current
    if (ta) {
      ta.style.height = 'auto'
      ta.style.height = Math.min(ta.scrollHeight, 160) + 'px'
    }
  }

  return (
    <div className="h-full flex flex-col">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <BrainCircuit size={52} className="text-blue-500 mb-4 opacity-70" />
            <h2 className="text-xl font-semibold text-white mb-2">BA Agent ready</h2>
            <p className="text-gray-400 mb-8 max-w-md">
              I can elicit requirements, generate documents, create user stories,
              map processes, analyze data, and integrate with JIRA.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-2 gap-2 w-full max-w-2xl">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => onSend(s)}
                  className="text-left text-sm bg-gray-900 hover:bg-gray-800 border border-gray-700 hover:border-blue-600 text-gray-300 px-4 py-3 rounded-xl transition-all"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, i) => (
            <div
              key={msg.id ?? i}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.role === 'assistant' && (
                <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center shrink-0 mt-0.5">
                  <BrainCircuit size={16} className="text-white" />
                </div>
              )}

              <div
                className={`max-w-3xl rounded-2xl px-4 py-3 ${
                  msg.role === 'user'
                    ? 'bg-blue-600 text-white rounded-br-sm'
                    : 'bg-gray-900 border border-gray-800 rounded-bl-sm'
                }`}
              >
                {msg.role === 'user' ? (
                  <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</p>
                ) : msg.content === '' ? (
                  <div className="flex gap-1 items-center py-1">
                    <span className="w-2 h-2 bg-blue-400 rounded-full animate-bounce [animation-delay:0ms]" />
                    <span className="w-2 h-2 bg-blue-400 rounded-full animate-bounce [animation-delay:150ms]" />
                    <span className="w-2 h-2 bg-blue-400 rounded-full animate-bounce [animation-delay:300ms]" />
                  </div>
                ) : (
                  <div className="prose-ba text-sm">
                    <ReactMarkdown remarkPlugins={[remarkGfm]} components={MD_COMPONENTS}>
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                )}
              </div>

              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center shrink-0 mt-0.5">
                  <User size={16} className="text-gray-300" />
                </div>
              )}
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="px-4 pb-4 pt-2 border-t border-gray-800 bg-gray-950">
        <div className="flex items-end gap-3 bg-gray-900 border border-gray-700 focus-within:border-blue-500 rounded-2xl px-4 py-3 transition-colors">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onInput={handleInput}
            onKeyDown={handleKeyDown}
            placeholder="Ask your BA Agent... (Shift+Enter for new line)"
            rows={1}
            className="flex-1 bg-transparent text-white placeholder-gray-500 resize-none focus:outline-none text-sm leading-relaxed"
            style={{ maxHeight: '160px' }}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isStreaming}
            className="shrink-0 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed text-white p-2 rounded-xl transition-colors"
          >
            <Send size={18} />
          </button>
        </div>
        <p className="text-xs text-gray-600 mt-1.5 text-center">
          BA Agent can make mistakes. Review important documents before sharing.
        </p>
      </div>
    </div>
  )
}

import { FormEvent, useState } from 'react'

interface ChatPanelProps {
  onSend: (message: string) => Promise<void>
  loading: boolean
  error: string | null
}

export function ChatPanel({ onSend, loading, error }: ChatPanelProps) {
  const [message, setMessage] = useState('')

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    const content = message.trim()
    if (!content || loading) return
    await onSend(content)
    setMessage('')
  }

  return (
    <section className="panel chat-panel">
      <div className="panel-heading">
        <p className="kicker">Live Chatbot</p>
        <h2>Support Console</h2>
        <p>Send a support message. A live LLM reply will be logged and classified automatically.</p>
      </div>

      <form onSubmit={handleSubmit} className="chat-form">
        <textarea
          placeholder="Example: I canceled last week but still got charged."
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          rows={4}
        />
        <button type="submit" disabled={loading || !message.trim()}>
          {loading ? 'Sending...' : 'Send Message'}
        </button>
      </form>

      {error ? <p className="error-text">{error}</p> : null}
    </section>
  )
}

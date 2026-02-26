import { useCallback, useEffect, useState } from 'react'

import { AnalyticsCards } from './components/AnalyticsCards'
import { ChatPanel } from './components/ChatPanel'
import { TraceTable } from './components/TraceTable'
import { getAnalytics, getTraces, sendChat } from './lib/api'
import type { Analytics, Category, Trace } from './types'

const REFRESH_MS = 20000

export default function App() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [traces, setTraces] = useState<Trace[]>([])
  const [loading, setLoading] = useState(true)
  const [chatLoading, setChatLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedCategory, setSelectedCategory] = useState<Category | 'All'>('All')

  const loadData = useCallback(async (category: Category | 'All') => {
    setLoading(true)
    try {
      const [analyticsData, traceData] = await Promise.all([getAnalytics(), getTraces(category)])
      setAnalytics(analyticsData)
      setTraces(traceData)
      setError(null)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load data'
      setError(message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData(selectedCategory)
    const timer = setInterval(() => {
      void loadData(selectedCategory)
    }, REFRESH_MS)
    return () => clearInterval(timer)
  }, [selectedCategory, loadData])

  const handleSend = async (message: string) => {
    setChatLoading(true)
    try {
      await sendChat(message)
      await loadData(selectedCategory)
      setError(null)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to send message'
      setError(msg)
    } finally {
      setChatLoading(false)
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="kicker">SupportLens</p>
          <h1>Chatbot Observability Dashboard</h1>
          <p>Monitor support conversations, classification quality, and latency in one place.</p>
        </div>
      </header>

      <section className="layout-grid">
        <ChatPanel onSend={handleSend} loading={chatLoading} error={error} />
        <AnalyticsCards analytics={analytics} loading={loading} />
      </section>

      <TraceTable
        traces={traces}
        loading={loading}
        selectedCategory={selectedCategory}
        onCategoryChange={setSelectedCategory}
      />
    </main>
  )
}

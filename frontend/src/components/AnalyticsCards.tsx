import type { Analytics } from '../types'

interface AnalyticsCardsProps {
  analytics: Analytics | null
  loading: boolean
}

export function AnalyticsCards({ analytics, loading }: AnalyticsCardsProps) {
  if (loading || !analytics) {
    return (
      <section className="panel">
        <h3>Analytics</h3>
        <p className="muted">Loading metrics...</p>
      </section>
    )
  }

  return (
    <section className="panel stats-panel">
      <div className="stats-summary">
        <article>
          <p>Total Traces</p>
          <h3>{analytics.total_traces}</h3>
        </article>
        <article>
          <p>Avg Response Time</p>
          <h3>{analytics.average_response_time_ms} ms</h3>
        </article>
      </div>

      <div className="stats-grid">
        {analytics.by_category.map((item) => (
          <article key={item.category} className="stat-card">
            <h4>{item.category}</h4>
            <p>{item.count} traces</p>
            <div className="progress-wrap">
              <span style={{ width: `${Math.min(100, item.percentage)}%` }} />
            </div>
            <strong>{item.percentage}%</strong>
          </article>
        ))}
      </div>
    </section>
  )
}

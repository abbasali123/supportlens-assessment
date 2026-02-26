import { Fragment, useMemo, useState } from 'react'

import type { Category, Trace } from '../types'

const CATEGORIES: Array<Category | 'All'> = [
  'All',
  'Billing',
  'Refund',
  'Account Access',
  'Cancellation',
  'General Inquiry',
]

const badgeClassMap: Record<Category, string> = {
  Billing: 'badge billing',
  Refund: 'badge refund',
  'Account Access': 'badge access',
  Cancellation: 'badge cancellation',
  'General Inquiry': 'badge general',
}

interface TraceTableProps {
  traces: Trace[]
  loading: boolean
  selectedCategory: Category | 'All'
  onCategoryChange: (category: Category | 'All') => void
}

function truncate(text: string, limit: number): string {
  return text.length > limit ? `${text.slice(0, limit)}...` : text
}

export function TraceTable({ traces, loading, selectedCategory, onCategoryChange }: TraceTableProps) {
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const rowCountLabel = useMemo(() => `${traces.length} trace${traces.length === 1 ? '' : 's'}`, [traces.length])

  return (
    <section className="panel table-panel">
      <div className="table-head">
        <div>
          <p className="kicker">Observability</p>
          <h3>Trace Timeline</h3>
          <p className="muted">{loading ? 'Refreshing traces...' : rowCountLabel}</p>
        </div>
        <select value={selectedCategory} onChange={(e) => onCategoryChange(e.target.value as Category | 'All')}>
          {CATEGORIES.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>User Message</th>
              <th>Bot Response</th>
              <th>Category</th>
              <th>Response Time</th>
            </tr>
          </thead>
          <tbody>
            {traces.map((trace) => {
              const expanded = trace.id === expandedId
              return (
                <Fragment key={trace.id}>
                  <tr onClick={() => setExpandedId(expanded ? null : trace.id)} className="click-row">
                    <td>{new Date(trace.timestamp).toLocaleString()}</td>
                    <td>{truncate(trace.user_message, 52)}</td>
                    <td>{truncate(trace.bot_response, 56)}</td>
                    <td><span className={badgeClassMap[trace.category]}>{trace.category}</span></td>
                    <td>{trace.response_time_ms} ms</td>
                  </tr>
                  {expanded ? (
                    <tr className="expanded-row">
                      <td colSpan={5}>
                        <strong>User</strong>
                        <p>{trace.user_message}</p>
                        <strong>Bot</strong>
                        <p>{trace.bot_response}</p>
                      </td>
                    </tr>
                  ) : null}
                </Fragment>
              )
            })}
          </tbody>
        </table>
        {!loading && traces.length === 0 ? <p className="muted empty">No traces for this category.</p> : null}
      </div>
    </section>
  )
}

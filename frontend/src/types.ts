export type Category = 'Billing' | 'Refund' | 'Account Access' | 'Cancellation' | 'General Inquiry'

export interface Trace {
  id: string
  user_message: string
  bot_response: string
  category: Category
  timestamp: string
  response_time_ms: number
}

export interface CategoryBreakdown {
  category: Category
  count: number
  percentage: number
}

export interface Analytics {
  total_traces: number
  average_response_time_ms: number
  by_category: CategoryBreakdown[]
}

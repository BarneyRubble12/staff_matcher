export type SeniorityLevel = 'Junior' | 'Mid-level' | 'Senior' | 'Principal' | 'Partner'

export type AvailabilityStatus = 
  | 'Available' 
  | 'Available Soon' 
  | 'On Assignment' 
  | 'On Leave'
  | 'Notice Period'

export interface Opportunity {
  id: string
  title: string
  description: string
  required_skills: string[]
  required_certifications: string[]
  required_seniority: SeniorityLevel
  region: string
  start_date: string
  urgency: string
  headcount: number
  client_name: string | null
  industry: string | null
}

export interface DimensionScore {
  score: number
  rationale: string
  details: Record<string, string | number | string[] | null>
}

export interface MatchResult {
  consultant_id: string
  consultant_name: string
  opportunity_id: string
  final_score: number
  dimension_scores: Record<string, DimensionScore>
  overall_rationale: string
  gaps: string[]
  availability_status: AvailabilityStatus
  available_date: string | null
}

export interface MatchResponse {
  opportunity_id: string
  matches: MatchResult[]
  total_candidates_evaluated: number
}

export type JobStatus = 'pending' | 'running' | 'complete' | 'failed'

export interface JobSubmittedResponse {
  job_id: string
  status: JobStatus
  poll_url: string
}

export interface JobStatusResponse {
  job_id: string
  opportunity_id: string
  status: JobStatus
  created_at: string
  completed_at: string | null
  results: MatchResult[] | null
  error: string | null
}

export type SortDirection = 'asc' | 'desc'
export type SortField = keyof Opportunity

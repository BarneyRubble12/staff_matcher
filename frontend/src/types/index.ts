export interface Opportunity {
  id: string
  title: string
  description: string
  required_skills: string[]
  required_certifications: string[]
  required_seniority: string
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
  availability_status: string
  available_date: string | null
}

export interface MatchResponse {
  opportunity_id: string
  matches: MatchResult[]
  total_candidates_evaluated: number
}

export type SortDirection = 'asc' | 'desc'
export type SortField = keyof Opportunity

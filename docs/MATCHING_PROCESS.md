# Staffing Matcher — Matching Process Documentation

## Table of Contents

1. [Overview](#overview)
2. [High-Level Architecture](#high-level-architecture)
3. [Pipeline Flow](#pipeline-flow)
4. [Detailed Implementation](#detailed-implementation)
   - [Node 1: Availability Filtering](#node-1-availability-filtering)
   - [Node 2: Deterministic Tool Execution](#node-2-deterministic-tool-execution)
   - [Node 3: Semantic Scoring](#node-3-semantic-scoring)
   - [Node 4: Final Score Calculation](#node-4-final-score-calculation)
   - [Node 5: Ranking and Result Building](#node-5-ranking-and-result-building)
5. [Scoring Algorithms](#scoring-algorithms)
6. [Design Decisions and Justifications](#design-decisions-and-justifications)
7. [Configuration](#configuration)
8. [Examples](#examples)

---

## Overview

The Staffing Matcher uses a **5-node LangGraph pipeline** to match consultants to client opportunities. The pipeline combines:

- **Deterministic rule-based scoring** (skills, certifications, seniority, availability)
- **LLM-powered semantic analysis** (cultural fit, industry experience, soft skills)
- **Configurable weighted aggregation** (business-driven score combination)

**Key Design Principles:**
- **Explainability**: Every score has a natural language rationale
- **Composability**: Tools are pure functions, independently testable
- **Observability**: LangSmith traces every node, structlog logs every score
- **Configurability**: Weights and thresholds in YAML, not hardcoded
- **Graceful Degradation**: If LLM fails, falls back to deterministic scores

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     API Request (FastAPI)                        │
│              GET /match/{opportunity_id}                         │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Data Loading & Normalization                   │
│  • CRM → Opportunities  • Engage → Consultant Profiles          │
│  • Workday → HR Records • Alias Resolution (skills/certs)       │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              LangGraph Matching Pipeline (5 Nodes)               │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Node 1: Filter Availability                              │  │
│  │ Exclude unavailable consultants (Notice Period, etc.)    │  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
│  ┌──────────────────▼───────────────────────────────────────┐  │
│  │ Node 2: Run Deterministic Tools                          │  │
│  │ • skill_match  • cert_match                              │  │
│  │ • seniority_check  • availability_check                  │  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
│  ┌──────────────────▼───────────────────────────────────────┐  │
│  │ Node 3: Semantic Scoring (LLM)                           │  │
│  │ Claude/OpenAI analyzes qualitative fit                   │  │
│  │ Fallback: Average deterministic scores if LLM fails      │  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
│  ┌──────────────────▼───────────────────────────────────────┐  │
│  │ Node 4: Calculate Final Scores                           │  │
│  │ Weighted aggregation of 5 dimensions                     │  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
│  ┌──────────────────▼───────────────────────────────────────┐  │
│  │ Node 5: Rank and Build Results                           │  │
│  │ Sort by score, construct MatchResult objects             │  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
└─────────────────────┼────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Ranked Match Results                           │
│  JSON response with scores, rationales, gaps, metadata          │
└─────────────────────────────────────────────────────────────────┘
```

---

## Pipeline Flow

### Step-by-Step Execution

1. **API receives request** for opportunity matching
2. **Data loading**: Connectors load from CRM, Engage, Workday
3. **Normalization**: Raw data → validated Pydantic models, alias resolution
4. **Graph initialization**: Create initial state with opportunity, consultants, HR records
5. **Node 1 executes**: Filter by availability status
6. **Node 2 executes**: Run 4 deterministic tools on filtered consultants
7. **Node 3 executes**: LLM semantic scoring (or fallback)
8. **Node 4 executes**: Calculate weighted final scores
9. **Node 5 executes**: Rank by score, build rich MatchResult objects
10. **API returns**: JSON response with ranked matches

**State Evolution:**
```python
Initial State:
{
    "opportunity": Opportunity(...),
    "consultants": [ConsultantProfile(...)],
    "hr_records": {id: HrRecord(...)},
    "config": {...}
}

After Node 1:
+ "available_consultant_ids": ["cons-001", "cons-002", ...]

After Node 2:
+ "tool_results": {
    "cons-001": {
        "skill_match": DimensionScore(score=0.85, ...),
        "cert_match": DimensionScore(score=1.0, ...),
        ...
    }
}

After Node 3:
+ "semantic_scores": {
    "cons-001": DimensionScore(score=0.72, ...)
}

After Node 4:
+ "final_scores": {
    "cons-001": 0.834
}

After Node 5:
+ "match_results": [MatchResult(...), ...]  # Sorted by score
```

---

## Detailed Implementation

### Node 1: Availability Filtering

**Location:** `src/staffing_matcher/agent/graph.py::filter_availability_node`

**Purpose:** Pre-screen consultants by availability status to avoid scoring unavailable candidates.

**Implementation:**

```python
# Availability State Machine
if status == NOTICE_PERIOD:
    return EXCLUDED  # Consultant is leaving
elif status == AVAILABLE:
    return INCLUDED  # Immediately available
elif status in [AVAILABLE_SOON, ON_ASSIGNMENT, ON_LEAVE]:
    # Check if available_date is at least 14 days before start
    if available_date <= (start_date - 14 days):
        return INCLUDED
    else:
        return EXCLUDED
```

**Business Justification:**
- **Performance**: Reduces candidate pool before expensive operations
- **Cost Optimization**: Avoids LLM API calls for unavailable consultants
- **Practical**: No point scoring someone who can't start on time

**Configuration:**
- `availability_window_days`: Default 14 days (configurable in `settings.yaml`)

**Example:**
```
Opportunity start: 2024-04-15
Window: 14 days
Consultant available: 2024-03-30
Days before start: 16 days → INCLUDED (16 >= 14)
```

---

### Node 2: Deterministic Tool Execution

**Location:** `src/staffing_matcher/agent/graph.py::run_deterministic_tools_node`

**Purpose:** Calculate objective, rule-based scores for 4 dimensions.

**Tools Executed:**

#### 1. Skill Match (`skill_match.py`)

**Algorithm:** Requirement Coverage (Precision-based)

```python
score = len(required_skills ∩ consultant_skills) / len(required_skills)
```

**Why NOT True Jaccard?**

True Jaccard would be: `intersection / union`

**Problem with Jaccard:**
- Penalizes consultants with diverse skill sets
- Example:
  - Required: [Python, AWS, Docker]
  - Consultant A: [Python, AWS] → Precision: 2/3 = 0.67, Jaccard: 2/5 = 0.40
  - Consultant B: [Python, AWS, React, Node, K8s, ...] → Precision: 2/3 = 0.67, Jaccard: 2/10 = 0.20
  - Consultant B has MORE skills but gets PENALIZED under Jaccard!

**Our Approach (Precision):**
- Focus on requirements: "Does consultant have what we need?"
- Doesn't penalize breadth of experience
- Intuitive: "This person has 67% of required skills"

**Scoring Thresholds:**
- `1.0`: Perfect match (all required skills)
- `≥0.7`: Strong match
- `≥0.4`: Partial match
- `<0.4`: Weak match

**Example:**
```
Required: [Python, AWS, Docker, Kubernetes]
Consultant: [Python, AWS, Kubernetes, React, Node.js]

Matched: {Python, AWS, Kubernetes} = 3 skills
Missing: {Docker} = 1 skill
Score: 3/4 = 0.75 (Strong match)
Rationale: "Strong match: 3/4 required skills. Missing: Docker"
```

#### 2. Certification Match (`cert_match.py`)

**Algorithm:** Same as skill match (requirement coverage)

**Data Merging Strategy:**
```python
consultant_certs = set(engage_certs) | set(workday_certs)  # Union
```

**Why Union?**
- Engage may have recent certifications not yet in Workday
- Workday may have historical certifications not in Engage
- Union ensures we don't miss valid certifications
- Duplicates automatically handled by set operations

**Example:**
```
Required: [AWS Certified Solutions Architect, PMP]
Engage: [AWS Certified Solutions Architect]
Workday: [PMP, CISSP]
Merged: [AWS Certified Solutions Architect, PMP, CISSP]

Matched: 2/2 = 1.0 (Perfect match)
```

#### 3. Seniority Check (`seniority_check.py`)

**Algorithm:** Hierarchical Comparison

**Hierarchy:**
```
Junior (0) < Mid-Level (1) < Senior (2) < Principal (3) < Partner (4)
```

**Scoring Logic:**
```python
difference = consultant_rank - required_rank

if difference == 0:    score = 1.0   # Perfect match
elif difference == 1:  score = 0.8   # One level over (flight risk)
elif difference == -1: score = 0.5   # One level under (capability gap)
elif difference > 1:   score = 0.3   # Significantly over (high flight risk)
else:                  score = 0.0   # Significantly under (unacceptable)
```

**Business Justification:**

| Scenario | Score | Rationale |
|----------|-------|-----------|
| Exact match | 1.0 | Perfect fit |
| +1 (overqualified) | 0.8 | May leave for more challenging work |
| -1 (underqualified) | 0.5 | Risky but possible with mentorship |
| +2 (very overqualified) | 0.3 | High flight risk, likely to leave quickly |
| -2 (very underqualified) | 0.0 | Cannot perform required duties |

**Example:**
```
Required: Senior
Consultant: Mid-Level
Difference: 1 - 2 = -1
Score: 0.5
Rationale: "Consultant is one level below required (Mid-Level vs Senior). 
            Underqualified but may be considered."
```

#### 4. Availability Check (`availability_check.py`)

**Algorithm:** Status-based scoring with date validation

**Scoring Logic:**
```python
if status == AVAILABLE:           score = 1.0
elif status == AVAILABLE_SOON:    score = 0.8 (if date within window)
elif status == ON_ASSIGNMENT:     score = 0.6 (if ends before start)
elif status == ON_LEAVE:          score = 0.5 (if returns before start)
elif status == NOTICE_PERIOD:     score = 0.0
```

**Date Calculation:**
```python
days_until_available = available_date - opportunity.start_date
# Negative = available BEFORE start (good)
# Positive = available AFTER start (bad)

# Check if available at least window_days before start
if days_until_available <= -window_days:
    PASS
else:
    FAIL (or reduced score)
```

**Example:**
```
Opportunity start: 2024-04-15
Window: 14 days
Consultant status: ON_ASSIGNMENT
Assignment ends: 2024-03-30

days_until_available = 2024-03-30 - 2024-04-15 = -16 days
Check: -16 <= -14 → PASS
Score: 0.6
Rationale: "Current assignment ends 16 days before start (2024-03-30)"
```

---

### Node 3: Semantic Scoring

**Location:** `src/staffing_matcher/agent/graph.py::run_semantic_scoring_node`

**Purpose:** Evaluate qualitative factors that deterministic tools cannot capture.

**What It Evaluates:**
- Cultural fit and communication style
- Industry experience relevance
- Project complexity alignment
- Leadership and collaboration indicators
- Soft skills and team dynamics

**Implementation:**

```python
# PRIMARY PATH: Use LLM
if llm_client:
    scorer = SemanticScorer(llm_client)
    semantic_scores = scorer.score_batch(
        opportunity, 
        consultants, 
        tool_results  # Provides context to LLM
    )

# FALLBACK PATH: Average deterministic scores
else:
    avg_score = (skill_score + cert_score + seniority_score) / 3
    semantic_score = DimensionScore(
        score=avg_score,
        rationale="Fallback semantic score (LLM not available)"
    )
```

**LLM Prompt Structure:**
```
You are evaluating consultant-opportunity fit.

Opportunity:
- Title: {role_title}
- Description: {description}
- Required Skills: {required_skills}
- Client: {client}

Consultant:
- Name: {name}
- Bio: {bio}
- Skills: {skills}
- Project History: {project_history}

Deterministic Scores (for context):
- Skill Match: {skill_score} - {skill_rationale}
- Certification: {cert_score} - {cert_rationale}
- Seniority: {seniority_score} - {seniority_rationale}

Evaluate semantic alignment considering:
1. Cultural fit and communication style
2. Industry experience relevance
3. Project complexity alignment
4. Leadership potential

Return JSON:
{
  "score": 0.0-1.0,
  "rationale": "explanation",
  "strengths": ["strength1", "strength2"],
  "concerns": ["concern1", "concern2"]
}
```

**Fallback Strategy:**
- If LLM API fails → Use average of deterministic scores
- Ensures pipeline never fails completely
- Logged at WARNING level for visibility

**Cost Optimization:**
- Only runs on consultants who passed availability filtering
- Reduces unnecessary API calls

---

### Node 4: Final Score Calculation

**Location:** `src/staffing_matcher/agent/graph.py::calculate_final_scores_node`

**Purpose:** Aggregate 5 dimension scores into single final score using configurable weights.

**Formula:**
```
final_score = (skill × 0.40) + 
              (seniority × 0.20) + 
              (cert × 0.15) + 
              (availability × 0.10) + 
              (semantic × 0.15)
```

**Weight Rationale:**

| Dimension | Weight | Justification |
|-----------|--------|---------------|
| Skill | 40% | Most important - can they do the work? |
| Seniority | 20% | Second most important - right experience level? |
| Certification | 15% | Important for client requirements |
| Semantic | 15% | Qualitative fit matters |
| Availability | 10% | Least weight since already pre-filtered |

**Configuration:**
Weights loaded from `config/settings.yaml`:
```yaml
scoring:
  weights:
    skill_match: 0.40
    seniority: 0.20
    cert_match: 0.15
    availability: 0.10
    semantic: 0.15
```

**Example Calculation:**
```
Consultant A:
- Skill: 0.85
- Seniority: 1.0
- Cert: 0.67
- Availability: 1.0
- Semantic: 0.72

final_score = (0.85 × 0.40) + (1.0 × 0.20) + (0.67 × 0.15) + 
              (1.0 × 0.10) + (0.72 × 0.15)
            = 0.34 + 0.20 + 0.10 + 0.10 + 0.11
            = 0.85
```

---

### Node 5: Ranking and Result Building

**Location:** `src/staffing_matcher/agent/graph.py::rank_and_build_results_node`

**Purpose:** Sort consultants by final score and construct rich MatchResult objects.

**Process:**
1. Sort consultants by `final_score` (descending)
2. For each consultant, build `MatchResult` containing:
   - Final score
   - All dimension scores with rationales
   - Overall rationale (concatenated from all tools)
   - Gaps (missing skills and certifications)
   - Availability information
   - Consultant metadata

**MatchResult Structure:**
```python
{
    "consultant_id": "cons-001",
    "consultant_name": "Jane Smith",
    "opportunity_id": "opp-001",
    "final_score": 0.85,
    "dimension_scores": {
        "skill_match": {
            "score": 0.85,
            "rationale": "Strong match: 3/4 required skills. Missing: Docker",
            "details": {...}
        },
        "cert_match": {...},
        "seniority": {...},
        "availability": {...},
        "semantic": {...}
    },
    "overall_rationale": "Strong technical fit with 85% skill match...",
    "gaps": ["Docker"],
    "availability_status": "Available",
    "available_date": null
}
```

**Observability:**
Each candidate logged to structured logs:
```json
{
  "event": "candidate_scored",
  "opportunity_id": "opp-001",
  "candidate_id": "cons-001",
  "final_score": 0.85,
  "skill_score": 0.85,
  "seniority_score": 1.0,
  "cert_score": 0.67,
  "availability_score": 1.0,
  "semantic_score": 0.72
}
```

Low-scoring candidates (<0.3) logged at WARNING level.

---

## Scoring Algorithms

### Summary Table

| Tool | Algorithm | Formula | Range |
|------|-----------|---------|-------|
| **Skill Match** | Requirement Coverage | `matched / required` | 0.0-1.0 |
| **Cert Match** | Requirement Coverage | `matched / required` | 0.0-1.0 |
| **Seniority** | Hierarchical Comparison | Based on rank difference | 0.0-1.0 |
| **Availability** | Status + Date Check | Based on status & timing | 0.0-1.0 |
| **Semantic** | LLM Analysis | Claude/OpenAI evaluation | 0.0-1.0 |
| **Final Score** | Weighted Average | `Σ(score_i × weight_i)` | 0.0-1.0 |

### Why Precision Instead of Jaccard?

**Jaccard Similarity:**
```
J(A, B) = |A ∩ B| / |A ∪ B|
```

**Precision (Our Approach):**
```
P(A, B) = |A ∩ B| / |A|  (where A = required, B = consultant)
```

**Comparison:**
```
Required: [Python, AWS, Docker]
Consultant: [Python, AWS, React, Node, Kubernetes, TypeScript]

Intersection: {Python, AWS} = 2
Union: {Python, AWS, Docker, React, Node, Kubernetes, TypeScript} = 7

Jaccard: 2/7 = 0.29 (Poor score despite having 67% of requirements!)
Precision: 2/3 = 0.67 (Accurate representation of requirement coverage)
```

**Justification:**
1. **Requirement-focused**: We care if consultant has what we need
2. **Doesn't penalize breadth**: More skills = better, not worse
3. **Intuitive**: "67% of requirements met" vs "29% overlap"
4. **Business-aligned**: Matches how sourcing coordinators think

---

## Design Decisions and Justifications

### 1. Why LangGraph Instead of Custom Pipeline?

**Decision:** Use LangGraph for orchestration

**Justification:**
- **Typed state machine**: Explicit state transitions, no hidden state
- **Observability**: Built-in LangSmith tracing
- **Testability**: Each node independently testable
- **Maintainability**: Clear pipeline structure vs spaghetti code

### 2. Why Pre-filter Availability?

**Decision:** Filter availability before scoring

**Justification:**
- **Performance**: Reduces candidate pool by ~30-40%
- **Cost**: Avoids LLM API calls for unavailable consultants
- **Practical**: No point scoring someone who can't start

**Impact:**
```
Without filtering: 100 consultants × 5 tools = 500 operations + 100 LLM calls
With filtering: 60 consultants × 5 tools = 300 operations + 60 LLM calls
Savings: 40% reduction in operations, 40% reduction in LLM costs
```

### 3. Why Fallback for Semantic Scoring?

**Decision:** Fall back to deterministic average if LLM fails

**Justification:**
- **Reliability**: Pipeline never fails completely
- **Graceful degradation**: Still provides useful results
- **Transparency**: Logged at WARNING level for visibility

### 4. Why Configurable Weights?

**Decision:** Load weights from YAML, not hardcode

**Justification:**
- **Business flexibility**: Adjust scoring model without code changes
- **Experimentation**: A/B test different weight configurations
- **Domain expertise**: Let business users tune the model

### 5. Why Merge Certifications from Two Sources?

**Decision:** Union of Engage + Workday certifications

**Justification:**
- **Completeness**: Engage has recent, Workday has historical
- **Data quality**: Different systems may have different data
- **No false negatives**: Better to include than exclude

---

## Configuration

### Scoring Weights (`config/settings.yaml`)

```yaml
scoring:
  weights:
    skill_match: 0.40      # 40% - Most important
    seniority: 0.20        # 20% - Experience level
    cert_match: 0.15       # 15% - Client requirements
    availability: 0.10     # 10% - Already pre-filtered
    semantic: 0.15         # 15% - Qualitative fit
  
  thresholds:
    min_skill_match: 0.3   # Minimum skill score to consider
    min_cert_match: 0.0    # Minimum cert score (0 = optional)
    availability_window_days: 14  # Days before start consultant must be available
```

### LLM Configuration

```yaml
llm:
  provider: anthropic
  model: claude-haiku-4-5-20251001
  temperature: 0.1       # Low temperature for consistency
  max_tokens: 500
  api_key_env_var: ANTHROPIC_API_KEY
```

---

## Examples

### Example 1: Perfect Match

**Opportunity:**
- Role: Senior Python Developer
- Required Skills: [Python, AWS, Docker, Kubernetes]
- Required Certs: [AWS Certified Solutions Architect]
- Required Seniority: Senior
- Start Date: 2024-04-15

**Consultant:**
- Skills: [Python, AWS, Docker, Kubernetes, React]
- Certs: [AWS Certified Solutions Architect, PMP]
- Seniority: Senior
- Availability: Available

**Scores:**
- Skill: 4/4 = 1.0 (Perfect match)
- Cert: 1/1 = 1.0 (All required certs)
- Seniority: 1.0 (Exact match)
- Availability: 1.0 (Immediately available)
- Semantic: 0.95 (Strong cultural fit, relevant experience)

**Final Score:**
```
(1.0 × 0.40) + (1.0 × 0.20) + (1.0 × 0.15) + (1.0 × 0.10) + (0.95 × 0.15)
= 0.40 + 0.20 + 0.15 + 0.10 + 0.14
= 0.99
```

**Result:** Top-ranked candidate

---

### Example 2: Partial Match

**Opportunity:**
- Role: Senior Full-Stack Developer
- Required Skills: [Python, React, Node.js, PostgreSQL]
- Required Certs: []
- Required Seniority: Senior
- Start Date: 2024-05-01

**Consultant:**
- Skills: [Python, React, MongoDB, AWS]
- Certs: []
- Seniority: Mid-Level
- Availability: On Assignment (ends 2024-04-10)

**Scores:**
- Skill: 2/4 = 0.5 (Missing Node.js, PostgreSQL)
- Cert: 1.0 (No certs required)
- Seniority: 0.5 (One level below)
- Availability: 0.6 (Assignment ends 21 days before start)
- Semantic: 0.65 (Good potential, needs mentorship)

**Final Score:**
```
(0.5 × 0.40) + (0.5 × 0.20) + (1.0 × 0.15) + (0.6 × 0.10) + (0.65 × 0.15)
= 0.20 + 0.10 + 0.15 + 0.06 + 0.10
= 0.61
```

**Result:** Mid-tier candidate, consider with mentorship plan

---

### Example 3: Poor Match (Filtered Out)

**Opportunity:**
- Role: Principal Architect
- Required Skills: [System Design, Cloud Architecture, Leadership]
- Required Seniority: Principal
- Start Date: 2024-04-01

**Consultant:**
- Skills: [Python, JavaScript]
- Seniority: Junior
- Availability: Notice Period

**Scores:**
- **Filtered out at Node 1** (Notice Period)
- Never reaches scoring phase

**Result:** Excluded before any scoring

---

## Conclusion

The Staffing Matcher pipeline is designed for:
- **Accuracy**: Combines objective metrics with qualitative assessment
- **Explainability**: Every score has a clear rationale
- **Flexibility**: Configurable weights and thresholds
- **Reliability**: Graceful degradation when LLM unavailable
- **Performance**: Early filtering reduces unnecessary computation
- **Observability**: Full tracing and structured logging

For implementation details, see the inline code comments in:
- `src/staffing_matcher/tools/skill_match.py`
- `src/staffing_matcher/tools/cert_match.py`
- `src/staffing_matcher/tools/seniority_check.py`
- `src/staffing_matcher/tools/availability_check.py`
- `src/staffing_matcher/agent/graph.py`
- `src/staffing_matcher/scorer/semantic_scorer.py`

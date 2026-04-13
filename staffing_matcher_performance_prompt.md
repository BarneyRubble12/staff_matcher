# StaffMatcher — Pipeline Performance Optimization Prompt

> Use in Windsurf Cascade (Planning mode).
> Reference this file in the Cascade input:
> "Read `staffing_matcher_performance_prompt.md` and implement the optimizations
>  as described. Start with Deliverable 0 and wait for my confirmation before
>  proceeding with each deliverable."

---

## Problem statement

The current matching pipeline processes consultants sequentially — one LLM call
per consultant, each blocking the next. With 50 consultants this is slow.
With thousands of real consultants it becomes unusable. The synchronous FastAPI
endpoint compounds the problem by holding the HTTP connection open for the
entire duration.

This prompt implements three layers of optimization:

1. **Tighten the deterministic pre-filter** — fewer consultants reach the LLM
2. **Parallelize LLM calls** with `asyncio` + a concurrency semaphore
3. **Make the API non-blocking** with background jobs and a polling endpoint

---

## Deliverable 0 — Analyse before changing anything

Before writing a single line of code, read and report on the following.
Your analysis will drive the specific implementation decisions.

### 0.1 Read the pre-filter

Find the deterministic pre-filter (skill_match_tool, seniority_check_tool,
avail_check_tool, cert_match_tool or equivalent). Report:

- The exact threshold that decides whether a consultant proceeds to LLM scoring
  (e.g. "skill coverage >= 0.4")
- Whether ALL four dimensions are checked, or only some
- Whether the filter runs before or after any data normalisation
- The return type — does it return a boolean, a score, or a structured result?

### 0.2 Read the LLM scorer

Find the semantic scorer. Report:

- Is it `async` or synchronous?
- Does it use `anthropic.AsyncAnthropic` or `anthropic.Anthropic`?
- How long is the prompt approximately (rough token estimate)?
- Does it make one API call per consultant, or is there any batching?
- What is the current `max_tokens` setting for the scorer?

### 0.3 Read the LangGraph graph

Find the LangGraph graph definition. Report:

- Which node calls the semantic scorer?
- Is the graph currently using `ainvoke` or `invoke`?
- Is there any fan-out / parallel branch in the graph, or is it a linear chain?
- How is the list of consultants iterated — a loop inside a node, or one node
  per consultant?

### 0.4 Read the API endpoint

Find the `POST /match/{opportunity_id}` endpoint (or equivalent). Report:

- Is the route defined with `async def` or `def`?
- Does it call `graph.invoke()` or `graph.ainvoke()`?
- Is there any timeout set on the endpoint?
- What is the response model?

### 0.5 Read the settings

Find `backend/config/settings.yaml`. Report:

- Current scoring weight values
- Current pre-filter threshold (if configured there)
- Any concurrency or rate-limit settings (likely absent — note that)

Report all findings in a structured summary.
Do NOT make any changes until confirmed.

---

## Deliverable 1 — Tighten the pre-filter

The cheapest LLM call is the one you never make.

### 1.1 Raise the minimum threshold

Based on your analysis, locate where the pre-filter threshold is defined.
Update `backend/config/settings.yaml` to add explicit threshold configuration
if not already present:

```yaml
matching:
  # Minimum combined deterministic score to proceed to LLM scoring.
  # Consultants below this threshold are excluded before any LLM call is made.
  # Tune this value: higher = fewer LLM calls = cheaper + faster, but risks
  # missing borderline candidates.
  pre_filter_threshold: 0.45

  # Minimum skill coverage specifically (independent of combined score).
  # A consultant with 0 relevant skills should never reach the LLM.
  min_skill_coverage: 0.30

  # Maximum number of consultants to send to LLM scoring per opportunity.
  # Acts as a hard cap regardless of threshold. Protects against large datasets.
  max_llm_candidates: 20
```

### 1.2 Enforce the hard cap

In the pre-filter code, after applying the threshold filter, add a hard cap:

```python
# After threshold filtering, sort by combined deterministic score descending
# and take only the top N candidates for LLM scoring
filtered = sorted(filtered, key=lambda c: c.deterministic_score, reverse=True)
filtered = filtered[:settings.matching.max_llm_candidates]
```

This is the single most impactful cost control. With 1000 consultants and a
well-tuned threshold, you should be sending 15-30 to the LLM, not 500.

### 1.3 Add a combined deterministic score

If the pre-filter currently runs each tool independently without producing a
combined score for sorting, add one. The formula must match the weights in
settings.yaml:

```python
def combined_deterministic_score(
    skill_score: float,
    seniority_score: float,
    cert_score: float,
    availability_score: float,
    weights: ScoringWeights,
) -> float:
    """
    Weighted sum of deterministic dimensions only.
    Used for pre-filter ranking BEFORE LLM scoring.
    Semantic score is 0 at this stage — redistribute its weight proportionally.
    """
    total_weight = (
        weights.skill + weights.seniority + weights.cert + weights.availability
    )
    return (
        skill_score * weights.skill / total_weight
        + seniority_score * weights.seniority / total_weight
        + cert_score * weights.cert / total_weight
        + availability_score * weights.availability / total_weight
    )
```

Place this function in `backend/src/staffing_matcher/tools/scoring.py`
(create if it does not exist) and import it in the pre-filter.

### 1.4 Unit tests for the updated pre-filter

Update or create `backend/tests/unit/test_pre_filter.py`:

```gherkin
# tests/features/pre_filter.feature

Feature: Deterministic pre-filter
  Scenario: Consultant below skill threshold is excluded before LLM
    Given an opportunity requiring 5 skills
    And a consultant with 0 matching skills
    When the pre-filter runs
    Then the consultant is excluded
    And no LLM call is made

  Scenario: Hard cap limits LLM candidates
    Given an opportunity with 100 consultants passing the threshold
    When the pre-filter runs
    Then at most max_llm_candidates consultants proceed to LLM scoring
    And they are the top-scoring by deterministic score

  Scenario: Threshold is read from settings
    Given pre_filter_threshold is set to 0.60 in settings
    And a consultant with combined deterministic score of 0.55
    When the pre-filter runs
    Then the consultant is excluded
```

Confirm Deliverable 1 before proceeding.

---

## Deliverable 2 — Async LLM client

The LLM calls must become async before parallelization is possible.

### 2.1 Switch to AsyncAnthropic

Find the LLM client implementation in `backend/src/staffing_matcher/core/llm_client.py`
(or equivalent). Based on your analysis:

If the client uses `anthropic.Anthropic` (synchronous), replace it with
`anthropic.AsyncAnthropic`. The interface must not change — only the
internal implementation becomes async.

```python
import anthropic
from anthropic import AsyncAnthropic

class AnthropicLLMClient:
    def __init__(self, settings: Settings):
        self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model = settings.llm.model
        self._max_tokens = settings.llm.max_tokens

    async def generate(self, prompt: str, max_tokens: int | None = None) -> str:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens or self._max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
```

### 2.2 Make the semantic scorer async

Find the semantic scorer. Change its `score` method signature from synchronous
to async:

```python
async def score(
    self,
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
) -> SemanticScore:
    prompt = self._build_prompt(opportunity, consultant, hr_record)
    response = await self.llm_client.generate(prompt=prompt, max_tokens=500)
    return self._parse_response(response)
```

The `_build_prompt` and `_parse_response` methods remain synchronous —
only the `score` method that calls the LLM becomes async.

### 2.3 Update LangGraph node to async

Find the LangGraph node that calls the semantic scorer. Make it an `async`
function. LangGraph supports async node functions natively — no graph
structure changes needed:

```python
async def semantic_scoring_node(state: GraphState) -> GraphState:
    # implementation in Deliverable 3
    ...
```

### 2.4 Update tests

Update `backend/tests/unit/test_llm_client.py` and
`backend/tests/unit/test_semantic_scorer.py` to use `pytest-asyncio`:

```python
import pytest

@pytest.mark.asyncio
async def test_generate_returns_string(mock_anthropic_client):
    client = AnthropicLLMClient(settings=test_settings)
    result = await client.generate("test prompt")
    assert isinstance(result, str)
```

Add `pytest-asyncio` to dev dependencies if not already present:
```bash
uv add --dev pytest-asyncio
```

Add to `backend/pyproject.toml` under `[tool.pytest.ini_options]`:
```toml
asyncio_mode = "auto"
```

Confirm Deliverable 2 before proceeding.

---

## Deliverable 3 — Parallel LLM scoring with semaphore

This is the core performance fix. Instead of awaiting each LLM call in sequence,
run all calls concurrently with a semaphore to cap Anthropic API concurrency.

### 3.1 Add concurrency settings

Add to `backend/config/settings.yaml`:

```yaml
matching:
  # ... existing settings ...

  # Maximum concurrent Anthropic API calls.
  # Anthropic rate limits vary by tier. Start conservative (5) and increase
  # only if you confirm your tier supports higher throughput.
  # Tier 1: ~5 safe · Tier 2: ~10 safe · Tier 3+: ~20 safe
  llm_concurrency: 5

  # Timeout per individual LLM scoring call in seconds.
  # If a single call exceeds this, it is cancelled and the consultant receives
  # a semantic_score of 0.0 with a note in the rationale.
  llm_timeout_seconds: 15
```

### 3.2 Implement parallel scoring in the LangGraph node

Replace the sequential scoring loop in the LangGraph semantic scoring node
with a parallel implementation using `asyncio.gather` and a `Semaphore`:

```python
import asyncio
from structlog import get_logger

log = get_logger(__name__)

async def semantic_scoring_node(state: GraphState) -> GraphState:
    candidates = state["pre_filtered_candidates"]
    opportunity = state["opportunity"]

    if not candidates:
        return {**state, "scored_candidates": []}

    semaphore = asyncio.Semaphore(state["settings"].matching.llm_concurrency)
    timeout = state["settings"].matching.llm_timeout_seconds

    async def score_one(candidate: CandidateProfile) -> ScoredCandidate:
        async with semaphore:
            try:
                async with asyncio.timeout(timeout):
                    semantic = await scorer.score(
                        opportunity=opportunity,
                        consultant=candidate.profile,
                        hr_record=candidate.hr_record,
                    )
                    return candidate.with_semantic_score(semantic)
            except TimeoutError:
                log.warning(
                    "llm_scoring_timeout",
                    candidate_id=candidate.profile.employee_id,
                    opportunity_id=opportunity.opportunity_id,
                    timeout_seconds=timeout,
                )
                return candidate.with_semantic_score(
                    SemanticScore(score=0.0, rationale="Scoring timed out")
                )
            except Exception as e:
                log.error(
                    "llm_scoring_error",
                    candidate_id=candidate.profile.employee_id,
                    opportunity_id=opportunity.opportunity_id,
                    error=str(e),
                    exc_info=True,
                )
                return candidate.with_semantic_score(
                    SemanticScore(score=0.0, rationale=f"Scoring error: {str(e)}")
                )

    scored = await asyncio.gather(*[score_one(c) for c in candidates])

    log.info(
        "parallel_scoring_complete",
        opportunity_id=opportunity.opportunity_id,
        total_candidates=len(candidates),
        scored=len(scored),
        concurrency=state["settings"].matching.llm_concurrency,
    )

    return {**state, "scored_candidates": list(scored)}
```

**Critical:** `asyncio.gather` runs all coroutines concurrently but respects
the semaphore. With `llm_concurrency=5`, at most 5 Anthropic API calls are
in-flight at any time. This prevents rate limit errors while achieving
near-maximum throughput.

### 3.3 Ensure the graph uses ainvoke

Find where `graph.invoke()` is called in the matching service or agent layer.
Replace with `graph.ainvoke()`:

```python
# Before
result = graph.invoke(initial_state, config=config)

# After
result = await graph.ainvoke(initial_state, config=config)
```

### 3.4 Performance logging

Add timing to the scoring node so you can measure actual improvement:

```python
import time

start = time.monotonic()
scored = await asyncio.gather(*[score_one(c) for c in candidates])
elapsed = time.monotonic() - start

log.info(
    "parallel_scoring_complete",
    opportunity_id=opportunity.opportunity_id,
    total_candidates=len(candidates),
    elapsed_seconds=round(elapsed, 2),
    avg_seconds_per_candidate=round(elapsed / len(candidates), 2) if candidates else 0,
    concurrency=state["settings"].matching.llm_concurrency,
)
```

### 3.5 Tests

Create `backend/tests/unit/test_parallel_scoring.py`:

```gherkin
Feature: Parallel LLM scoring

  Scenario: All candidates scored concurrently
    Given 10 candidates pass the pre-filter
    And LLM concurrency is set to 5
    When the semantic scoring node runs
    Then all 10 candidates receive a semantic score
    And no more than 5 concurrent LLM calls are made at any time

  Scenario: Timed-out candidate receives zero semantic score
    Given a candidate whose LLM call exceeds llm_timeout_seconds
    When the semantic scoring node runs
    Then that candidate receives semantic_score of 0.0
    And the rationale contains "timed out"
    And other candidates are scored normally

  Scenario: Failed LLM call does not abort the batch
    Given one candidate causes an LLM API error
    When the semantic scoring node runs
    Then that candidate receives semantic_score of 0.0
    And all other candidates are scored normally
```

Confirm Deliverable 3 before proceeding.

---

## Deliverable 4 — Non-blocking API with background jobs

With even 20 parallel LLM calls, a single match run can take 3-10 seconds.
Holding an HTTP connection open that long is fragile — load balancers time out,
mobile connections drop, and the user sees a spinner with no feedback.

Replace the synchronous endpoint with a job-based pattern:
submit → poll → retrieve.

### 4.1 In-memory job store

For the MVP, use a simple in-memory dictionary. Add to
`backend/src/staffing_matcher/core/job_store.py`:

```python
import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, UTC
from enum import Enum
from typing import Any

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"

@dataclass
class MatchJob:
    job_id: str
    opportunity_id: str
    status: JobStatus = JobStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    result: list[Any] | None = None
    error: str | None = None

# Module-level store — fine for MVP single-process deployment
# Replace with Redis when deploying multiple workers
_jobs: dict[str, MatchJob] = {}
_lock = asyncio.Lock()

async def create_job(opportunity_id: str) -> MatchJob:
    async with _lock:
        job = MatchJob(job_id=str(uuid.uuid4()), opportunity_id=opportunity_id)
        _jobs[job.job_id] = job
        return job

async def get_job(job_id: str) -> MatchJob | None:
    return _jobs.get(job_id)

async def update_job(job_id: str, **kwargs) -> None:
    async with _lock:
        if job_id in _jobs:
            for k, v in kwargs.items():
                setattr(_jobs[job_id], k, v)
```

Add a note in the file:
```python
# NOTE: This is an in-memory store suitable for MVP / single-process deployment.
# For production with multiple uvicorn workers or horizontal scaling,
# replace with a Redis-backed store (e.g. using redis-py with asyncio).
```

### 4.2 New API endpoints

Replace the existing synchronous match endpoint with three endpoints.
Add to `backend/src/staffing_matcher/api/` (new file or extend existing):

```python
from fastapi import BackgroundTasks

# 1. Submit a match job — returns immediately
@router.post("/match/{opportunity_id}/submit", response_model=JobSubmittedResponse)
async def submit_match_job(
    opportunity_id: str,
    background_tasks: BackgroundTasks,
):
    """
    Submit a match job. Returns a job_id immediately.
    Use GET /match/jobs/{job_id} to poll for results.
    """
    job = await create_job(opportunity_id)
    background_tasks.add_task(run_match_job, job.job_id, opportunity_id)
    return JobSubmittedResponse(
        job_id=job.job_id,
        status=job.status,
        poll_url=f"/match/jobs/{job.job_id}",
    )

# 2. Poll job status and results
@router.get("/match/jobs/{job_id}", response_model=JobStatusResponse)
async def get_match_job(job_id: str):
    """
    Poll job status. When status == 'complete', results are included.
    Frontend should poll every 2 seconds until status is complete or failed.
    """
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(
        job_id=job.job_id,
        opportunity_id=job.opportunity_id,
        status=job.status,
        created_at=job.created_at,
        completed_at=job.completed_at,
        results=job.result,
        error=job.error,
    )

# 3. Keep the synchronous endpoint but add a deprecation warning in its docstring
# Do NOT remove it yet — the frontend still uses it. It will be removed in a
# follow-up prompt once the frontend polling is implemented.
@router.post("/match/{opportunity_id}", response_model=list[MatchResultResponse])
async def match_opportunity_sync(opportunity_id: str):
    """
    DEPRECATED: Use POST /match/{opportunity_id}/submit instead.
    This endpoint blocks until all scoring is complete and will be removed
    in a future version.
    """
    # existing implementation unchanged
    ...
```

### 4.3 Background task runner

```python
async def run_match_job(job_id: str, opportunity_id: str) -> None:
    log = get_logger(__name__)
    await update_job(job_id, status=JobStatus.RUNNING)

    try:
        log.info("match_job_started", job_id=job_id, opportunity_id=opportunity_id)
        start = time.monotonic()

        results = await matching_service.run(opportunity_id)

        elapsed = time.monotonic() - start
        log.info(
            "match_job_complete",
            job_id=job_id,
            opportunity_id=opportunity_id,
            elapsed_seconds=round(elapsed, 2),
            result_count=len(results),
        )
        await update_job(
            job_id,
            status=JobStatus.COMPLETE,
            result=results,
            completed_at=datetime.now(UTC),
        )
    except Exception as e:
        log.error(
            "match_job_failed",
            job_id=job_id,
            opportunity_id=opportunity_id,
            error=str(e),
            exc_info=True,
        )
        await update_job(
            job_id,
            status=JobStatus.FAILED,
            error=str(e),
            completed_at=datetime.now(UTC),
        )
```

### 4.4 Response models

Add to the API models file:

```python
class JobSubmittedResponse(BaseModel):
    job_id: str
    status: JobStatus
    poll_url: str

class JobStatusResponse(BaseModel):
    job_id: str
    opportunity_id: str
    status: JobStatus
    created_at: datetime
    completed_at: datetime | None
    results: list[MatchResultResponse] | None = None
    error: str | None = None
```

### 4.5 Tests

```gherkin
Feature: Non-blocking match API

  Scenario: Submit returns immediately with job_id
    Given a valid opportunity_id
    When POST /match/{opportunity_id}/submit is called
    Then the response status is 202
    And the response contains a job_id
    And the response contains a poll_url
    And the response time is under 200ms

  Scenario: Polling returns pending then complete
    Given a submitted job
    When GET /match/jobs/{job_id} is polled before completion
    Then status is "pending" or "running"
    When GET /match/jobs/{job_id} is polled after completion
    Then status is "complete"
    And results is a non-empty list

  Scenario: Failed job returns error
    Given a job that encounters an error during scoring
    When GET /match/jobs/{job_id} is polled after failure
    Then status is "failed"
    And error field contains a message
    And results is null
```

Confirm Deliverable 4 before proceeding.

---

## Deliverable 5 — Frontend polling integration

Update the frontend to use the new job-based endpoints instead of the
synchronous one.

### 5.1 Update API client

In `frontend/src/api/client.ts`, add:

```typescript
export interface MatchJob {
  job_id: string
  opportunity_id: string
  status: 'pending' | 'running' | 'complete' | 'failed'
  created_at: string
  completed_at: string | null
  results: MatchResult[] | null
  error: string | null
  poll_url: string
}

export const submitMatchJob = (opportunityId: string): Promise<MatchJob> =>
  apiFetch(`/match/${opportunityId}/submit`, { method: 'POST' })

export const pollMatchJob = (jobId: string): Promise<MatchJob> =>
  apiFetch(`/match/jobs/${jobId}`)
```

### 5.2 Update useCandidateMatch hook

Replace the current `useQuery` implementation with a polling-aware version
using TanStack Query's `refetchInterval`:

```typescript
import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { submitMatchJob, pollMatchJob } from '../api/client'

export function useCandidateMatch(opportunityId: string | null) {
  const [jobId, setJobId] = useState<string | null>(null)

  // Step 1: submit the job when opportunityId is set
  const submitMutation = useMutation({
    mutationFn: () => submitMatchJob(opportunityId!),
    onSuccess: (data) => setJobId(data.job_id),
  })

  // Step 2: poll until complete
  const pollQuery = useQuery({
    queryKey: ['match-job', jobId],
    queryFn: () => pollMatchJob(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      // Stop polling when terminal state reached
      if (status === 'complete' || status === 'failed') return false
      return 2000 // poll every 2 seconds
    },
    staleTime: 0, // always refetch — this is live job status
  })

  // Trigger submit when opportunityId changes
  useEffect(() => {
    if (opportunityId && !jobId) {
      submitMutation.mutate()
    }
    if (!opportunityId) {
      setJobId(null)
    }
  }, [opportunityId])

  const isLoading =
    submitMutation.isPending ||
    (!!jobId && pollQuery.data?.status !== 'complete' && pollQuery.data?.status !== 'failed')

  return {
    candidates: pollQuery.data?.results ?? [],
    isLoading,
    isError: pollQuery.data?.status === 'failed' || pollQuery.isError,
    error: pollQuery.data?.error ?? null,
    status: pollQuery.data?.status ?? null,
  }
}
```

### 5.3 Progress indicator in CandidatePanel

While the job is `pending` or `running`, show a Mantine `Progress` bar
with `animated` and `striped` props instead of skeleton cards:

```tsx
// In CandidatePanel.tsx, replace skeleton loading state with:
{isLoading && (
  <Stack gap="md" p="md">
    <Progress value={100} animated striped color="indigo" size="sm" />
    <Text size="sm" c="dimmed" ta="center">
      Analysing candidates...
    </Text>
    <Text size="xs" c="dimmed" ta="center">
      This may take a few seconds
    </Text>
  </Stack>
)}

{status === 'failed' && (
  <Alert color="red" icon={<IconAlertCircle />} variant="light" m="md">
    Analysis failed. Please try again.
  </Alert>
)}
```

This gives the user honest feedback instead of a fake skeleton that implies
instant results.

Confirm Deliverable 5 before proceeding.

---

## Deliverable 6 — Prompt optimization (cost reduction)

Parallel calls solve the latency problem. This deliverable reduces the
per-call token cost — which directly reduces the Anthropic API bill.

### 6.1 Audit the current prompt

Read `backend/prompts/semantic_alignment.j2` (or equivalent).
Report the approximate token count for a typical prompt (input + output).

### 6.2 Trim the prompt

The semantic scorer's job is narrow: assess skill alignment between a
consultant profile and a job requirement. Apply these reductions:

**Remove from the prompt:**
- Any preamble explaining what LangGraph or the matching system is
- Any instructions that belong in the system prompt but are in the user prompt
- Any field that is already handled by the deterministic tools
  (exact skill matches, exact cert matches, exact seniority match)
  — the LLM does not need to re-evaluate these, only the semantic gaps

**What the prompt should focus on exclusively:**
- Skills in the job description that are NOT in `required_skills` (free text)
- Implicit skills that can be inferred from project history
- Semantic gaps: does the consultant's experience suggest capability in
  an area even if the skill name doesn't match exactly?
- A confidence-weighted rationale (2-3 sentences max)

**Enforce a short output format:**

```
The LLM must respond ONLY in this exact JSON format. No preamble, no markdown.

{
  "score": 0.82,
  "rationale": "Strong NLP background from project history covers the ML requirement.
                Missing cloud-native deployment experience is a gap."
}

score: float between 0.0 and 1.0
rationale: maximum 2 sentences, plain text, no bullet points
```

### 6.3 Reduce max_tokens

The current `max_tokens` is likely set high as a default. Since the output
is now a constrained JSON object of ~50 tokens, update settings:

```yaml
llm:
  model: claude-haiku-4-5-20251001
  max_tokens: 150    # was likely 500 — JSON score + 2-sentence rationale needs ~80-120
  temperature: 0.1
```

This alone cuts per-call cost by ~70% compared to `max_tokens: 500`.

### 6.4 Update prompt file

Rewrite `backend/prompts/semantic_alignment.j2` (or equivalent) applying
the above rules. Preserve the Jinja2 template variables — only change the
prompt text and output format instructions.

### 6.5 Update the response parser

The scorer's `_parse_response` method must now parse the constrained JSON.
Make it defensive — if the LLM returns malformed JSON despite instructions,
fall back gracefully:

```python
def _parse_response(self, response: str) -> SemanticScore:
    try:
        # Strip any accidental markdown fences
        clean = response.strip().strip('`').removeprefix('json').strip()
        data = json.loads(clean)
        return SemanticScore(
            score=max(0.0, min(1.0, float(data["score"]))),
            rationale=str(data.get("rationale", "No rationale provided")),
        )
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        log.warning(
            "semantic_score_parse_error",
            response_preview=response[:200],
            error=str(e),
        )
        return SemanticScore(score=0.0, rationale="Unable to parse scoring response")
```

Confirm Deliverable 6 before proceeding.

---

## Expected performance improvement

After all deliverables, the expected improvement at scale:

| Scenario | Before | After |
|---|---|---|
| 50 consultants, 1 opp | ~50-100s | ~3-8s |
| 200 consultants, 1 opp | ~200-400s | ~5-12s |
| 1000 consultants, 1 opp | unusable | ~8-20s |
| Cost per 1000-consultant run | ~$0.50+ | ~$0.02-0.05 |

The cost estimate assumes: 20 consultants reach LLM after pre-filter,
Haiku pricing, 150 max_tokens, trimmed prompt (~300 input tokens).

---

## What NOT to do

- Do not remove the synchronous endpoint until the frontend polling is confirmed working
- Do not set `llm_concurrency` above 10 without confirming your Anthropic tier
  supports it — rate limit errors will cause silent scoring failures
- Do not use `threading` or `multiprocessing` — `asyncio` is sufficient and
  avoids GIL complexity with I/O-bound LLM calls
- Do not add Redis or a task queue (Celery, RQ) — the in-memory job store is
  sufficient for MVP single-process deployment. Note it as a future upgrade.
- Do not change the LangGraph graph topology — only the node implementation changes

---

## Completion checklist

```
Pipeline performance optimization complete
──────────────────────────────────────────────────────────────────
[ ] Deliverable 0: pre-filter, scorer, graph, endpoint, settings analysed
[ ] Deliverable 0: findings reported before any changes made

[ ] Deliverable 1: pre_filter_threshold, min_skill_coverage, max_llm_candidates
    added to settings.yaml
[ ] Deliverable 1: hard cap enforced — top N by deterministic score only
[ ] Deliverable 1: combined_deterministic_score function in tools/scoring.py
[ ] Deliverable 1: pre-filter BDD tests passing

[ ] Deliverable 2: AsyncAnthropic client replacing synchronous client
[ ] Deliverable 2: semantic scorer score() method is async
[ ] Deliverable 2: LangGraph scoring node is async def
[ ] Deliverable 2: pytest-asyncio added, asyncio_mode = "auto" in pyproject.toml
[ ] Deliverable 2: async unit tests passing

[ ] Deliverable 3: llm_concurrency and llm_timeout_seconds in settings.yaml
[ ] Deliverable 3: asyncio.gather + Semaphore in scoring node
[ ] Deliverable 3: timeout handling — timed-out candidate gets score 0.0
[ ] Deliverable 3: error handling — failed candidate does not abort batch
[ ] Deliverable 3: performance timing logged per run
[ ] Deliverable 3: graph uses ainvoke
[ ] Deliverable 3: parallel scoring BDD tests passing

[ ] Deliverable 4: MatchJob dataclass and in-memory job store
[ ] Deliverable 4: POST /match/{id}/submit endpoint (returns 202 + job_id)
[ ] Deliverable 4: GET /match/jobs/{job_id} polling endpoint
[ ] Deliverable 4: synchronous endpoint kept but marked deprecated
[ ] Deliverable 4: background task runner with error handling and logging
[ ] Deliverable 4: JobSubmittedResponse and JobStatusResponse models
[ ] Deliverable 4: job API BDD tests passing

[ ] Deliverable 5: submitMatchJob and pollMatchJob in frontend API client
[ ] Deliverable 5: useCandidateMatch hook uses submit + poll pattern
[ ] Deliverable 5: CandidatePanel shows animated progress bar while polling
[ ] Deliverable 5: failed job shows error alert in panel

[ ] Deliverable 6: current prompt token count audited and reported
[ ] Deliverable 6: prompt trimmed — LLM only evaluates semantic gaps
[ ] Deliverable 6: output constrained to JSON {score, rationale}
[ ] Deliverable 6: max_tokens reduced to 150 in settings.yaml
[ ] Deliverable 6: _parse_response updated with defensive JSON parsing
[ ] Deliverable 6: pytest --cov passes at >= 85%
──────────────────────────────────────────────────────────────────
```

# Async API Integration Guide

## Overview

The Staffing Matcher API now supports **non-blocking async matching** using a submit + poll pattern. This provides a better user experience by:

- Returning immediately (no 30-60s wait)
- Showing real-time progress updates
- Allowing users to navigate away and come back
- Preventing browser timeouts

## API Endpoints

### 1. Submit Match Job (Non-blocking)

**POST** `/api/v1/match/{opportunity_id}/submit`

Submit a matching job for background processing. Returns immediately with a `job_id`.

**Query Parameters:**
- `max_results` (optional, default: 10): Maximum number of results to return

**Response (202 Accepted):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "poll_url": "/api/v1/match/jobs/550e8400-e29b-41d4-a716-446655440000"
}
```

### 2. Poll Job Status

**GET** `/api/v1/match/jobs/{job_id}`

Poll for job status and results. Frontend should poll every 2 seconds until status is `complete` or `failed`.

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "opportunity_id": "opp-123",
  "status": "running",  // "pending" | "running" | "complete" | "failed"
  "created_at": "2026-04-12T20:00:00Z",
  "completed_at": null,
  "results": null,  // Array of MatchResult when status === "complete"
  "error": null     // Error message when status === "failed"
}
```

**When Complete:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "opportunity_id": "opp-123",
  "status": "complete",
  "created_at": "2026-04-12T20:00:00Z",
  "completed_at": "2026-04-12T20:00:08Z",
  "results": [
    {
      "consultant_id": "c1",
      "consultant_name": "Jane Doe",
      "final_score": 0.92,
      ...
    }
  ],
  "error": null
}
```

### 3. Legacy Blocking Endpoint (Deprecated)

**GET** `/api/v1/match/{opportunity_id}`

⚠️ **DEPRECATED**: This endpoint blocks until all scoring is complete (30-60s). Use the async pattern instead.

## Frontend Integration

### Using the `useMatchJob` Hook

```typescript
import { useMatchJob } from '../hooks/useMatchJob'

function MyComponent() {
  const { matches, isLoading, status, progress, startMatching } = useMatchJob()

  const handleMatch = async () => {
    await startMatching('opp-123', 10)
  }

  return (
    <div>
      {isLoading && <div>{progress}</div>}
      {matches && <div>Found {matches.length} matches</div>}
    </div>
  )
}
```

### Status Flow

```
pending → running → complete
                 ↘ failed
```

- **pending**: Job queued, waiting to start
- **running**: Actively scoring candidates (show progress UI)
- **complete**: Results ready (display matches)
- **failed**: Error occurred (show error message)

### Polling Strategy

The `useMatchJob` hook automatically:
1. Submits the job via POST
2. Polls every 2 seconds via GET
3. Stops polling when status is `complete` or `failed`
4. Cleans up on unmount

## Backend Architecture

### Job Store

The backend uses an **in-memory job store** (`job_store.py`) suitable for MVP single-process deployment.

**For production with multiple workers:**
- Replace with Redis-backed store
- Use `redis-py` with asyncio
- Or integrate a task queue (Celery, RQ)

### Background Tasks

FastAPI's `BackgroundTasks` runs the matching pipeline asynchronously:

```python
@router.post("/match/{opportunity_id}/submit")
async def submit_match_job(
    opportunity_id: str,
    background_tasks: BackgroundTasks,
    ...
):
    job = await job_store.create_job(opportunity_id)
    background_tasks.add_task(run_match_job, job.job_id, ...)
    return JobSubmittedResponse(job_id=job.job_id, ...)
```

## Performance Impact

### Before (Blocking)
- User clicks "Match" → waits 30-60s → sees results
- Browser may timeout
- Poor UX, can't navigate away

### After (Async)
- User clicks "Match" → sees "Analyzing..." immediately
- Polls every 2s for updates
- Can navigate away and come back
- Results appear when ready (~8-10s with parallel scoring)

## Migration Guide

### Old Pattern (Deprecated)
```typescript
const { data, isLoading } = useQuery({
  queryKey: ['match', opportunityId],
  queryFn: () => getMatchResults(opportunityId),
})
```

### New Pattern (Recommended)
```typescript
const { matches, isLoading, progress, startMatching } = useMatchJob()

useEffect(() => {
  if (opportunityId) {
    startMatching(opportunityId)
  }
}, [opportunityId])
```

## Error Handling

The async API handles errors gracefully:

- **Network errors**: Polling stops, error displayed
- **Job failures**: Status becomes `failed`, error message in response
- **Timeouts**: Individual LLM calls timeout after 15s, return score 0.0
- **Partial failures**: One failed candidate doesn't abort the batch

## Testing

Run the backend tests:
```bash
cd backend
uv run pytest tests/unit/test_job_api.py -v
```

Test the API manually:
```bash
# Submit job
curl -X POST http://localhost:8000/api/v1/match/opp-123/submit

# Poll status
curl http://localhost:8000/api/v1/match/jobs/{job_id}
```

## Future Enhancements

1. **WebSocket support**: Real-time updates instead of polling
2. **Redis job store**: For multi-worker deployments
3. **Job expiration**: Auto-cleanup old completed jobs
4. **Progress percentage**: More granular progress tracking
5. **Job cancellation**: Allow users to cancel in-progress jobs

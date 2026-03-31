Feature: Observability
  As a developer
  I want structured logs and traces for every match run
  So that I can diagnose scoring issues without reading source code

  Scenario: Match run emits structured log per candidate
    Given a valid opportunity and a pool of candidates
    When I call POST /match/{opportunity_id}
    Then a "candidate_scored" log event is emitted for each candidate
    And each log event contains opportunity_id, candidate_id, and final_score

  Scenario: Request logging captures duration
    Given the API is running
    When I make any request to a matching endpoint
    Then the response contains an X-Request-ID header
    And a request log event is emitted with method, path, status_code, and duration_ms

  Scenario: Low-quality match logged at WARNING
    Given a candidate with very low skill overlap with an opportunity
    When the scoring pipeline runs
    Then the "candidate_scored" event for that candidate is emitted at WARNING level

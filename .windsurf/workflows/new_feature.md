---
description: End-to-end workflow for adding a new feature to Staffing Matcher
---

# Workflow: Adding a New Feature

This workflow guides you through the complete process of adding a new feature to the Staffing Matcher project, following BDD/TDD best practices and architectural constraints.

---

## Step 1: Write Gherkin `.feature` File

Start by defining the feature's behavior in a Gherkin `.feature` file before writing any implementation code.

### Actions:
1. Create a new file in `tests/features/<feature_name>.feature`
2. Write scenarios using Given/When/Then format
3. Focus on user-facing behavior, not implementation details

### Example:
```gherkin
# tests/features/industry_matching.feature
Feature: Industry Experience Matching
  As a staffing coordinator
  I want to match consultants based on industry experience
  So that I can find candidates with relevant domain expertise

  Scenario: Consultant with exact industry match
    Given an opportunity requiring "Healthcare" industry experience
    And a consultant with "Healthcare" industry experience
    When I request matches for the opportunity
    Then the consultant should receive a high industry match score
    And the rationale should mention "Healthcare" experience

  Scenario: Consultant with no industry match
    Given an opportunity requiring "Financial Services" industry experience
    And a consultant with "Retail" industry experience
    When I request matches for the opportunity
    Then the consultant should receive a low industry match score
    And the rationale should mention missing "Financial Services" experience
```

### Validation:
- [ ] Feature file uses proper Gherkin syntax
- [ ] Scenarios describe user-facing behavior
- [ ] Each scenario has Given/When/Then steps
- [ ] Scenarios cover happy path, edge cases, and error cases

---

## Step 2: Implement Step Definitions

Create step definitions that map Gherkin steps to Python test code.

### Actions:
1. Create or update `tests/features/step_defs/test_<feature>_steps.py`
2. Use `pytest-bdd` decorators to map steps to functions
3. Use fixtures for test data setup

### Example:
```python
# tests/features/step_defs/test_industry_matching_steps.py
from pytest_bdd import scenarios, given, when, then, parsers
from staffing_matcher.core.models import Opportunity, ConsultantProfile

scenarios('../industry_matching.feature')

@given(parsers.parse('an opportunity requiring "{industry}" industry experience'))
def opportunity_with_industry(industry):
    return Opportunity(
        id="opp-1",
        required_industry=industry,
        # ... other fields
    )

@given(parsers.parse('a consultant with "{industry}" industry experience'))
def consultant_with_industry(industry):
    return ConsultantProfile(
        id="consultant-1",
        industries=[industry],
        # ... other fields
    )

@when('I request matches for the opportunity')
def request_matches(opportunity, consultant, hr_record):
    # Call the matching pipeline
    pass

@then('the consultant should receive a high industry match score')
def verify_high_score(match_result):
    assert match_result["industry_match"]["score"] >= 0.8
```

### Validation:
- [ ] All Gherkin steps have corresponding step definitions
- [ ] Step definitions use fixtures for reusable test data
- [ ] Assertions are clear and specific
- [ ] Run `pytest tests/features/<feature>.feature` to verify (will fail until implementation)

---

## Step 3: Write Unit Tests

Write unit tests for the individual components that will implement the feature.

### Actions:
1. Identify which modules will be affected (tools, normaliser, connectors, etc.)
2. Create `tests/unit/<module>/test_<component>.py` files
3. Write tests for each public function
4. Follow the Arrange-Act-Assert pattern

### Example:
```python
# tests/unit/tools/test_industry_match.py
import pytest
from staffing_matcher.tools.industry_match import industry_match
from staffing_matcher.core.models import Opportunity, ConsultantProfile, HrRecord

def test_exact_industry_match():
    """Test perfect match when industries align exactly."""
    opportunity = Opportunity(id="1", required_industry="Healthcare")
    consultant = ConsultantProfile(id="1", industries=["Healthcare", "Tech"])
    hr_record = HrRecord(id="1")
    config = {"industry_match_threshold": 0.7}
    
    result = industry_match(opportunity, consultant, hr_record, config)
    
    assert result["score"] == 1.0
    assert "Healthcare" in result["rationale"]
    assert result["details"]["matched_industry"] == "Healthcare"

def test_no_industry_match():
    """Test low score when no industries overlap."""
    opportunity = Opportunity(id="1", required_industry="Financial Services")
    consultant = ConsultantProfile(id="1", industries=["Retail", "Manufacturing"])
    hr_record = HrRecord(id="1")
    config = {"industry_match_threshold": 0.7}
    
    result = industry_match(opportunity, consultant, hr_record, config)
    
    assert result["score"] == 0.0
    assert "Financial Services" in result["rationale"]

def test_partial_industry_match():
    """Test partial score for related industries."""
    # Test implementation
    pass
```

### Validation:
- [ ] Unit tests cover happy path, edge cases, and error conditions
- [ ] Each test is independent and can run in isolation
- [ ] Tests use descriptive names that explain what they verify
- [ ] Run `pytest tests/unit/<module>/` to verify (will fail until implementation)

---

## Step 4: Implement the Feature

Now implement the actual feature code to make the tests pass.

### Actions:
1. Create or update source files in `src/staffing_matcher/<module>/`
2. Follow architectural rules (see `.windsurf/rules.md`)
3. Use Pydantic models for data transfer
4. Add type hints to all functions
5. Write Google-style docstrings
6. Keep functions pure and deterministic (for tools)

### Example:
```python
# src/staffing_matcher/tools/industry_match.py
from typing import Any
from staffing_matcher.core.models import Opportunity, ConsultantProfile, HrRecord

def industry_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict[str, Any]
) -> dict[str, Any]:
    """
    Calculate industry experience match score.
    
    Args:
        opportunity: The opportunity being matched
        consultant: The consultant profile being evaluated
        hr_record: The HR record for the consultant
        config: Configuration dict with thresholds
    
    Returns:
        dict with score (0.0-1.0), rationale, and details
    """
    required_industry = opportunity.required_industry
    consultant_industries = consultant.industries
    
    if required_industry in consultant_industries:
        score = 1.0
        rationale = f"Consultant has exact {required_industry} experience"
        matched = required_industry
    else:
        score = 0.0
        rationale = f"Consultant lacks {required_industry} experience"
        matched = None
    
    return {
        "score": score,
        "rationale": rationale,
        "details": {
            "required_industry": required_industry,
            "consultant_industries": consultant_industries,
            "matched_industry": matched
        }
    }
```

### Integration Points:
- If adding a new tool, register it in `src/staffing_matcher/agent/graph.py`
- If adding a new model field, update Pydantic models in `src/staffing_matcher/core/models.py`
- If adding a new config parameter, update `config/settings.yaml` and `src/staffing_matcher/core/settings.py`
- If adding a new scoring dimension, update the scoring formula in the agent

### Validation:
- [ ] Implementation follows architectural rules
- [ ] No hardcoded values (use config)
- [ ] No prompt strings in Python files
- [ ] Type hints on all functions
- [ ] Docstrings on all public functions
- [ ] Run `pytest tests/unit/<module>/` - all unit tests should pass

---

## Step 5: Run Coverage Check

Verify that test coverage meets the 85% minimum threshold.

### Actions:
```bash
pytest --cov=src --cov-fail-under=85 --cov-report=term-missing
```

### What to Check:
- Overall coverage percentage ≥ 85%
- New modules have high coverage (ideally 90%+)
- Any uncovered lines are intentional (e.g., error handling for rare cases)

### If Coverage is Low:
1. Identify uncovered lines in the report
2. Add tests for missing scenarios
3. Use `# pragma: no cover` only for truly untestable code (with a comment explaining why)
4. Re-run coverage check

### Validation:
- [ ] Coverage ≥ 85% on `src/` directory
- [ ] All new code is covered by tests
- [ ] Coverage report shows no unexpected gaps

---

## Step 6: Update Documentation

If the feature changes any interfaces or adds new components, update the architecture documentation.

### Actions:
1. Review `docs/ARCHITECTURE.md`
2. Update relevant sections:
   - Component descriptions (if new component added)
   - Key interfaces (if interface changed)
   - Scoring model (if new dimension added)
   - Data flow (if flow changed)
3. Add an ADR if the feature involves an architectural decision

### Example Updates:
```markdown
# docs/ARCHITECTURE.md

## 5. Key Interfaces

### MatchResult
```python
class MatchResult(BaseModel):
    consultant_id: str
    opportunity_id: str
    final_score: float
    dimension_scores: dict[str, float]  # Added: industry_match
    rationale: str
    # ...
```

## 6. Scoring Model

The final score is calculated as:
```
final_score = (
    skill_match * 0.35 +
    seniority * 0.20 +
    cert_match * 0.15 +
    availability * 0.10 +
    semantic * 0.15 +
    industry_match * 0.05  # NEW
)
```
```

### Validation:
- [ ] All interface changes documented
- [ ] New components described
- [ ] Examples updated if needed
- [ ] ADR created if architectural decision made

---

## Step 7: Final Verification

Run the complete test suite and linting checks before committing.

### Actions:
```bash
# Run all tests
pytest

# Run BDD feature tests
pytest tests/features/

# Run coverage check
pytest --cov=src --cov-fail-under=85

# Run linting
ruff check .

# Run formatting check
ruff format --check .
```

### Validation:
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] All BDD feature tests pass
- [ ] Coverage ≥ 85%
- [ ] No linting errors
- [ ] Code is properly formatted

---

## Checklist Summary

Before marking a feature as complete, verify:

- [ ] **Step 1**: Gherkin `.feature` file created in `tests/features/`
- [ ] **Step 2**: Step definitions implemented in `tests/features/step_defs/`
- [ ] **Step 3**: Unit tests written in `tests/unit/`
- [ ] **Step 4**: Feature implemented in `src/staffing_matcher/`
- [ ] **Step 5**: Coverage check passes (`pytest --cov=src --cov-fail-under=85`)
- [ ] **Step 6**: Documentation updated in `docs/ARCHITECTURE.md`
- [ ] **Step 7**: All tests pass, linting clean

---

## Common Issues and Solutions

### Issue: BDD tests fail with "step not found"
**Solution**: Ensure step definitions use exact Gherkin step text with `parsers.parse()` for parameterized steps.

### Issue: Coverage below 85%
**Solution**: Run `pytest --cov=src --cov-report=html` and open `htmlcov/index.html` to see which lines are uncovered.

### Issue: Circular import errors
**Solution**: Move shared models to `core/models.py` and import from there. Avoid cross-imports between modules.

### Issue: Tests pass locally but fail in CI
**Solution**: Ensure tests don't depend on local file paths or environment-specific config. Use fixtures and test data.

---

## Example: Complete Feature Implementation

See `.windsurf/skills/matching_pipeline.md` for a complete example of adding a "Location Match" scoring dimension following this workflow.

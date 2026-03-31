---
description: How to extend the Staffing Matcher matching pipeline
---

# Skill: Extending the Matching Pipeline

This skill teaches you how to extend the Staffing Matcher's matching pipeline by adding new tools, data sources, or scoring dimensions. Follow these patterns to maintain architectural consistency.

---

## Adding a New Deterministic Tool

Deterministic tools are functions that perform rule-based scoring or validation (e.g., skill matching, certification checking, availability validation). They are used by the LangGraph agent during the matching process.

### 1. File Location
- Create the tool in `src/staffing_matcher/tools/<tool_name>.py`
- Example: `src/staffing_matcher/tools/industry_match.py`

### 2. Function Signature Contract

Every tool function must follow this contract:

```python
from staffing_matcher.core.models import Opportunity, ConsultantProfile, HrRecord

def <tool_name>(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict[str, Any]
) -> dict[str, Any]:
    """
    Brief description of what this tool does.
    
    Args:
        opportunity: The opportunity being matched
        consultant: The consultant profile being evaluated
        hr_record: The HR record for the consultant
        config: Configuration dict containing weights, thresholds, etc.
    
    Returns:
        dict with keys:
            - score: float between 0.0 and 1.0
            - rationale: str explaining the score
            - details: dict with any tool-specific metadata
    """
    # Implementation here
    return {
        "score": 0.85,
        "rationale": "Explanation of the score",
        "details": {"key": "value"}
    }
```

### 3. Key Requirements
- **Input types**: Must accept `Opportunity`, `ConsultantProfile`, `HrRecord`, and `config` dict
- **Return type**: Must return a dict with `score` (float 0.0-1.0), `rationale` (str), and `details` (dict)
- **Pure function**: No side effects, no external API calls, deterministic output
- **Type hints**: Full type annotations required on all parameters and return type
- **Docstring**: Google-style docstring with Args and Returns sections

### 4. Required Unit Test

Create `tests/unit/tools/test_<tool_name>.py`:

```python
import pytest
from staffing_matcher.tools.<tool_name> import <tool_name>
from staffing_matcher.core.models import Opportunity, ConsultantProfile, HrRecord

def test_<tool_name>_perfect_match():
    """Test tool returns high score for perfect match."""
    opportunity = Opportunity(...)  # Create test data
    consultant = ConsultantProfile(...)
    hr_record = HrRecord(...)
    config = {"threshold": 0.7}
    
    result = <tool_name>(opportunity, consultant, hr_record, config)
    
    assert result["score"] >= 0.9
    assert "rationale" in result
    assert isinstance(result["details"], dict)

def test_<tool_name>_no_match():
    """Test tool returns low score for no match."""
    # Similar structure, test edge cases
    pass

def test_<tool_name>_partial_match():
    """Test tool handles partial matches correctly."""
    pass
```

### 5. Integration with LangGraph Agent

After creating the tool, register it in `src/staffing_matcher/agent/graph.py`:

```python
from staffing_matcher.tools.<tool_name> import <tool_name>

# Add to the tool belt in the graph state
def matching_node(state: GraphState) -> GraphState:
    # ... existing tools ...
    <tool_name>_result = <tool_name>(
        state["opportunity"],
        state["consultant"],
        state["hr_record"],
        state["config"]
    )
    state["tool_results"]["<tool_name>"] = <tool_name>_result
    return state
```

---

## Adding a New Data Source Connector

Data source connectors abstract the loading of data from external systems (CRM, HR, profile databases). All connectors implement the `DataSourceConnector` protocol.

### 1. Protocol Definition

The protocol is defined in `src/staffing_matcher/connectors/protocol.py`:

```python
from typing import Protocol

class DataSourceConnector(Protocol):
    """Protocol for data source connectors."""
    
    def load(self) -> list[dict]:
        """
        Load data from the source.
        
        Returns:
            List of dictionaries representing raw records
        """
        ...
```

### 2. Implementation Pattern

Create `src/staffing_matcher/connectors/<source_name>_connector.py`:

```python
from pathlib import Path
from typing import Any

class <SourceName>Connector:
    """Connector for <source description>."""
    
    def __init__(self, config: dict[str, Any]) -> None:
        """
        Initialize the connector.
        
        Args:
            config: Configuration dict with connection parameters
        """
        self.config = config
        # Initialize connection, auth, etc.
    
    def load(self) -> list[dict]:
        """
        Load data from <source>.
        
        Returns:
            List of dictionaries with raw records
        """
        # Implementation: fetch data, handle pagination, errors
        return [{"field": "value"}, ...]
```

### 3. Registration Pattern

Connectors are instantiated in the application entry point or API layer:

```python
from staffing_matcher.connectors.<source_name>_connector import <SourceName>Connector

# In main.py or api/dependencies.py
def get_<source>_connector() -> <SourceName>Connector:
    config = load_config()  # From settings
    return <SourceName>Connector(config["<source>"])
```

### 4. Required Tests

Create `tests/unit/connectors/test_<source_name>_connector.py`:

```python
import pytest
from staffing_matcher.connectors.<source_name>_connector import <SourceName>Connector

def test_load_returns_list_of_dicts():
    """Test connector returns list of dictionaries."""
    connector = <SourceName>Connector(config={"key": "value"})
    result = connector.load()
    
    assert isinstance(result, list)
    assert all(isinstance(item, dict) for item in result)

def test_load_handles_empty_source():
    """Test connector handles empty data source gracefully."""
    pass

def test_load_handles_connection_error():
    """Test connector raises appropriate error on connection failure."""
    pass
```

### 5. Drop-in Replacement Guarantee

The key principle: **downstream code must not change when swapping connectors**.

```python
# This code should work with ANY connector implementation
def load_opportunities(connector: DataSourceConnector) -> list[Opportunity]:
    raw_data = connector.load()  # Protocol method
    return [normalize_opportunity(record) for record in raw_data]
```

---

## Adding a New Scoring Dimension

Scoring dimensions are weighted components of the final match score (e.g., skill match, seniority, certifications).

### 1. Add Configuration Entry

Update `config/settings.yaml`:

```yaml
scoring:
  weights:
    skill_match: 0.40
    seniority: 0.20
    cert_match: 0.15
    availability: 0.10
    semantic: 0.15
    <new_dimension>: 0.05  # Add new dimension (ensure total = 1.0)
  
  thresholds:
    <new_dimension>_min: 0.5  # Optional threshold
```

### 2. Create the Tool Function

Follow the "Adding a New Deterministic Tool" pattern above to create:
- `src/staffing_matcher/tools/<dimension>_tool.py`
- `tests/unit/tools/test_<dimension>_tool.py`

### 3. Add Weight Key to Settings Model

Update `src/staffing_matcher/core/settings.py`:

```python
from pydantic import BaseModel, Field

class ScoringWeights(BaseModel):
    skill_match: float = Field(ge=0.0, le=1.0)
    seniority: float = Field(ge=0.0, le=1.0)
    cert_match: float = Field(ge=0.0, le=1.0)
    availability: float = Field(ge=0.0, le=1.0)
    semantic: float = Field(ge=0.0, le=1.0)
    <new_dimension>: float = Field(ge=0.0, le=1.0)  # Add here
    
    @validator('*')
    def weights_sum_to_one(cls, v, values):
        """Ensure all weights sum to 1.0."""
        # Validation logic
        pass
```

### 4. Integrate into Scoring Pipeline

Update `src/staffing_matcher/agent/graph.py` to call the new tool and include its score in the final calculation:

```python
def scoring_node(state: GraphState) -> GraphState:
    weights = state["config"]["scoring"]["weights"]
    
    # Existing dimensions
    skill_score = state["tool_results"]["skill_match"]["score"]
    # ... other scores ...
    
    # New dimension
    <new_dimension>_score = state["tool_results"]["<new_dimension>"]["score"]
    
    final_score = (
        skill_score * weights["skill_match"] +
        # ... other weighted scores ...
        <new_dimension>_score * weights["<new_dimension>"]
    )
    
    state["final_score"] = final_score
    return state
```

### 5. Update Documentation

Add the new dimension to `docs/ARCHITECTURE.md` in the "Scoring model" section:

```markdown
### Scoring Dimensions

1. **Skill Match** (40%): ...
2. **Seniority** (20%): ...
3. **Certification Match** (15%): ...
4. **Availability** (10%): ...
5. **Semantic Alignment** (15%): ...
6. **<New Dimension>** (5%): <description of what it measures>
```

---

## Testing Checklist for Extensions

When adding any extension (tool, connector, or dimension), ensure:

- [ ] Unit tests written and passing (`pytest tests/unit/...`)
- [ ] Integration test added if cross-component (`pytest tests/integration/...`)
- [ ] Type hints on all functions
- [ ] Docstrings follow Google style
- [ ] No hardcoded values (use config)
- [ ] No prompt strings in Python files
- [ ] Coverage ≥ 85% (`pytest --cov=src --cov-fail-under=85`)
- [ ] Ruff linting passes (`ruff check .`)
- [ ] Documentation updated in `docs/ARCHITECTURE.md`

---

## Common Pitfalls to Avoid

❌ **Don't bypass the protocol**: Always use `DataSourceConnector` interface, never import data loaders directly  
❌ **Don't use plain dicts**: Use Pydantic models for all data transfer  
❌ **Don't hardcode weights**: Always load from `config/settings.yaml`  
❌ **Don't skip tests**: Every public function needs a unit test  
❌ **Don't mutate state**: Tools should be pure functions with no side effects  

---

## Example: Adding a "Location Match" Dimension

Here's a complete example of adding a new scoring dimension:

### Step 1: Add to config
```yaml
# config/settings.yaml
scoring:
  weights:
    location_match: 0.05
```

### Step 2: Create the tool
```python
# src/staffing_matcher/tools/location_match.py
from staffing_matcher.core.models import Opportunity, ConsultantProfile, HrRecord

def location_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict
) -> dict:
    """Calculate location match score based on region overlap."""
    opp_region = opportunity.region
    consultant_region = hr_record.region
    
    score = 1.0 if opp_region == consultant_region else 0.5
    
    return {
        "score": score,
        "rationale": f"Consultant in {consultant_region}, opportunity in {opp_region}",
        "details": {"opp_region": opp_region, "consultant_region": consultant_region}
    }
```

### Step 3: Write tests
```python
# tests/unit/tools/test_location_match.py
from staffing_matcher.tools.location_match import location_match

def test_same_region_perfect_score():
    # Test implementation
    pass
```

### Step 4: Integrate into graph
```python
# src/staffing_matcher/agent/graph.py
location_result = location_match(opp, consultant, hr, config)
state["tool_results"]["location_match"] = location_result
```

### Step 5: Update final score calculation
```python
final_score += location_result["score"] * weights["location_match"]
```

Done! The new dimension is now part of the matching pipeline.

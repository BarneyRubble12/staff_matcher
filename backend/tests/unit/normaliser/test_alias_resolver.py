"""Unit tests for alias resolver."""

import pytest

from staffing_matcher.normaliser.alias_resolver import AliasResolver


@pytest.fixture
def alias_map() -> dict[str, list[str]]:
    """Sample alias map for testing."""
    return {
        "Amazon Web Services": ["AWS", "aws", "Amazon Cloud"],
        "Python": ["python", "Python3"],
        "Machine Learning": ["ML", "ml"],
    }


@pytest.fixture
def resolver(alias_map: dict[str, list[str]]) -> AliasResolver:
    """Create alias resolver with test data."""
    return AliasResolver(alias_map)


def test_resolve_canonical_term(resolver: AliasResolver) -> None:
    """Test resolving a canonical term returns itself."""
    result = resolver.resolve("Amazon Web Services")
    assert result == "Amazon Web Services"


def test_resolve_alias_lowercase(resolver: AliasResolver) -> None:
    """Test resolving lowercase alias."""
    result = resolver.resolve("aws")
    assert result == "Amazon Web Services"


def test_resolve_alias_uppercase(resolver: AliasResolver) -> None:
    """Test resolving uppercase alias."""
    result = resolver.resolve("AWS")
    assert result == "Amazon Web Services"


def test_resolve_alias_mixed_case(resolver: AliasResolver) -> None:
    """Test resolving mixed case alias."""
    result = resolver.resolve("Python3")
    assert result == "Python"


def test_resolve_unknown_term(resolver: AliasResolver) -> None:
    """Test resolving unknown term returns original."""
    result = resolver.resolve("JavaScript")
    assert result == "JavaScript"


def test_resolve_with_whitespace(resolver: AliasResolver) -> None:
    """Test resolving term with leading/trailing whitespace."""
    result = resolver.resolve("  aws  ")
    assert result == "Amazon Web Services"


def test_resolve_list_with_duplicates(resolver: AliasResolver) -> None:
    """Test resolving list removes duplicates."""
    terms = ["AWS", "aws", "Amazon Web Services", "Python", "python"]
    result = resolver.resolve_list(terms)
    assert result == ["Amazon Web Services", "Python"]


def test_resolve_list_preserves_order(resolver: AliasResolver) -> None:
    """Test resolving list preserves first occurrence order."""
    terms = ["Python", "AWS", "ML"]
    result = resolver.resolve_list(terms)
    assert result == ["Python", "Amazon Web Services", "Machine Learning"]


def test_resolve_list_with_unknown_terms(resolver: AliasResolver) -> None:
    """Test resolving list with unknown terms."""
    terms = ["AWS", "JavaScript", "Python"]
    result = resolver.resolve_list(terms)
    assert result == ["Amazon Web Services", "JavaScript", "Python"]


def test_resolve_empty_list(resolver: AliasResolver) -> None:
    """Test resolving empty list."""
    result = resolver.resolve_list([])
    assert result == []


def test_reverse_map_built_correctly(alias_map: dict[str, list[str]]) -> None:
    """Test reverse map includes all aliases and canonical terms."""
    resolver = AliasResolver(alias_map)

    assert resolver._reverse_map["aws"] == "Amazon Web Services"
    assert resolver._reverse_map["amazon cloud"] == "Amazon Web Services"
    assert resolver._reverse_map["amazon web services"] == "Amazon Web Services"
    assert resolver._reverse_map["python"] == "Python"
    assert resolver._reverse_map["ml"] == "Machine Learning"

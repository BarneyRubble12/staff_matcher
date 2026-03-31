"""Alias resolution for skills and certifications."""

from __future__ import annotations


class AliasResolver:
    """
    Resolves skill and certification aliases to canonical forms.

    Uses a configurable alias map to normalize synonyms across data sources.
    """

    def __init__(self, alias_map: dict[str, list[str]]) -> None:
        """
        Initialize the alias resolver.

        Args:
            alias_map: Dictionary mapping canonical terms to lists of aliases
        """
        self.alias_map = alias_map
        self._reverse_map = self._build_reverse_map(alias_map)

    def _build_reverse_map(self, alias_map: dict[str, list[str]]) -> dict[str, str]:
        """
        Build reverse mapping from aliases to canonical terms.

        Args:
            alias_map: Dictionary mapping canonical terms to lists of aliases

        Returns:
            Dictionary mapping each alias (lowercase) to its canonical term
        """
        reverse_map: dict[str, str] = {}
        for canonical, aliases in alias_map.items():
            reverse_map[canonical.lower()] = canonical
            for alias in aliases:
                reverse_map[alias.lower()] = canonical
        return reverse_map

    def resolve(self, term: str) -> str:
        """
        Resolve a term to its canonical form.

        Args:
            term: The term to resolve (skill or certification name)

        Returns:
            Canonical form of the term, or the original term if no mapping exists
        """
        normalized = term.strip()
        canonical = self._reverse_map.get(normalized.lower())
        return canonical if canonical else normalized

    def resolve_list(self, terms: list[str]) -> list[str]:
        """
        Resolve a list of terms to their canonical forms.

        Args:
            terms: List of terms to resolve

        Returns:
            List of canonical terms with duplicates removed
        """
        resolved = [self.resolve(term) for term in terms]
        return list(dict.fromkeys(resolved))

"""JSON file connector for loading data from local JSON files."""

from __future__ import annotations

import json
from pathlib import Path


class JsonFileConnector:
    """
    Connector for loading data from JSON files.

    This is the MVP implementation used for development and testing.
    Future implementations will add REST API and OAuth connectors.
    """

    def __init__(self, file_path: str | Path) -> None:
        """
        Initialize the JSON file connector.

        Args:
            file_path: Path to the JSON file to load
        """
        self.file_path = Path(file_path)

    def load(self) -> list[dict]:
        """
        Load data from the JSON file.

        Returns:
            List of dictionaries representing raw records

        Raises:
            FileNotFoundError: If the file does not exist
            json.JSONDecodeError: If the file is not valid JSON
            ValueError: If the file does not contain a list
        """
        if not self.file_path.exists():
            raise FileNotFoundError(f"JSON file not found: {self.file_path}")

        with open(self.file_path) as f:
            data = json.load(f)

        if not isinstance(data, list):
            raise ValueError(f"Expected JSON file to contain a list, got {type(data).__name__}")

        return data

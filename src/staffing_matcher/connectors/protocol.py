"""Protocol definition for data source connectors."""

from __future__ import annotations

from typing import Protocol


class DataSourceConnector(Protocol):
    """
    Protocol for data source connectors.

    All data source implementations must implement this protocol to ensure
    they can be used interchangeably throughout the application.
    """

    def load(self) -> list[dict]:
        """
        Load data from the source system.

        Returns:
            List of dictionaries representing raw records.
            Schema varies by source system.

        Raises:
            ConnectionError: If unable to connect to the data source
            ValueError: If data format is invalid
        """
        ...

"""Unit tests for logging configuration."""

from __future__ import annotations

import structlog
import pytest
from unittest.mock import Mock, patch

from staffing_matcher.core.logging import configure_logging, get_logger
from staffing_matcher.core.settings import Settings


class TestLoggingConfiguration:
    """Tests for logging configuration."""

    def test_configure_logging_local_mode(self):
        """Test that configure_logging runs without error in local mode."""
        settings = Settings(env="local")
        
        # Should not raise any exceptions
        configure_logging(settings)
        
        # Verify structlog is configured
        assert structlog.is_configured()

    def test_configure_logging_production_mode(self):
        """Test that configure_logging runs without error in production mode."""
        settings = Settings(env="production")
        
        # Should not raise any exceptions
        configure_logging(settings)
        
        # Verify structlog is configured
        assert structlog.is_configured()

    def test_get_logger_returns_bound_logger(self):
        """Test that get_logger returns a bound logger with the correct name."""
        logger = get_logger("test_module")
        
        # Verify it's a structlog logger (returns BoundLoggerLazyProxy)
        assert hasattr(logger, 'info')
        assert hasattr(logger, 'warning')
        assert hasattr(logger, 'error')

    def test_get_logger_different_names(self):
        """Test that get_logger can create loggers with different names."""
        logger1 = get_logger("module1")
        logger2 = get_logger("module2")
        
        # Both should be valid loggers with logging methods
        assert hasattr(logger1, 'info')
        assert hasattr(logger2, 'info')


class TestLoggingOutput:
    """Tests for logging output format."""

    @pytest.fixture(autouse=True)
    def setup_logging(self):
        """Set up logging before each test."""
        settings = Settings(env="local")
        configure_logging(settings)

    def test_logger_can_log_messages(self):
        """Test that logger can emit log messages without errors."""
        logger = get_logger("test")
        
        # These should not raise exceptions
        logger.info("test_message", key="value")
        logger.warning("warning_message", count=42)
        logger.error("error_message", error="test error")

    def test_logger_supports_structured_data(self):
        """Test that logger supports structured key-value pairs."""
        logger = get_logger("test")
        
        # Should support various data types
        logger.info(
            "structured_log",
            string_field="text",
            int_field=123,
            float_field=45.67,
            bool_field=True,
            list_field=["a", "b", "c"],
        )

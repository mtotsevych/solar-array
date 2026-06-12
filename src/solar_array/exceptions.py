"""Custom exceptions raised by the solar array calculator."""

from __future__ import annotations


class SolarArrayError(Exception):
    """Base exception for all errors raised by this package."""


class InvalidPanelError(SolarArrayError, ValueError):
    """Raised when input panels violate a geometric or business constraint."""


class InvalidConfigurationError(SolarArrayError, ValueError):
    """Raised when a configuration object is constructed with bad values."""

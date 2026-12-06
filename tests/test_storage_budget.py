"""Tests for the 9.5 GB storage budget breaker and reminder."""
import pytest

from app.storage_budget import (
    budget_bytes,
    check_budget,
    reminder_bytes,
    storage_message,
    usage_percent,
)

GB = 1024 ** 3


def test_budget_is_9_5_gb():
    assert budget_bytes() == 9.5 * GB


def test_reminder_threshold_is_90_percent():
    assert reminder_bytes() == pytest.approx(0.9 * budget_bytes())


def test_check_budget_under_and_over():
    ok, message = check_budget(current=1 * GB, incoming=1 * GB)
    assert ok is True
    assert "9.5" in message or "GB" in message
    ok, message = check_budget(current=9.4 * GB, incoming=0.2 * GB)
    assert ok is False
    assert "exceed" in message.lower() or "budget" in message.lower()


def test_usage_percent_and_message():
    assert usage_percent(4.75 * GB) == pytest.approx(50.0)
    assert "50" in storage_message(4.75 * GB)
    warning = storage_message(9.2 * GB)
    assert "REMINDER" in warning or "warning" in warning.lower()

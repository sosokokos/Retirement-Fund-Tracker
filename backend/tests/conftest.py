"""
conftest.py - pytest setup shared by all tests.

Points data.py at tests/fixtures/ (tiny made-up prices + plan.json) so tests
never depend on real market data or on the committed prices/ folder.
"""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def use_fixture_data(monkeypatch):
    """Before every test, set FUND_DATA_DIR to the fixtures folder."""
    monkeypatch.setenv("FUND_DATA_DIR", str(Path(__file__).parent / "fixtures"))

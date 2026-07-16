"""
Test configuration — ensures tests use a separate database
so they never wipe the production/dev database.

Uses pytest_configure hook (runs before any test module import)
to set the DATABASE_URL environment variable.
"""
import os


def pytest_configure(config):
    """Runs before any test module is imported."""
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_inventory.db"


def pytest_unconfigure(config):
    """Cleanup after all tests."""
    try:
        os.remove("test_inventory.db")
    except FileNotFoundError:
        pass

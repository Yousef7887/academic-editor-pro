"""Small shared helpers for the test-suite."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def ids(findings):
    return {f.rule_id for f in findings}

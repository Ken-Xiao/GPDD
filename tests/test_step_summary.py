"""Tests for StepSummary error tracking."""


def test_step_summary_tracks_errors():
    """Test that StepSummary properly tracks errors."""
    from gpdd_os.models import StepSummary
    summary = StepSummary(step="extract")
    summary.total_items = 5
    summary.succeeded = 3
    summary.failed = 2
    summary.errors.append({"file": "test.xlsx", "error": "parse error", "type": "ValueError"})

    from dataclasses import asdict
    d = asdict(summary)
    assert d["step"] == "extract"
    assert d["failed"] == 2
    assert d["succeeded"] == 3
    assert d["total_items"] == 5
    assert len(d["errors"]) == 1
    assert d["errors"][0]["file"] == "test.xlsx"


def test_step_summary_with_warnings():
    """Test that StepSummary tracks warnings."""
    from gpdd_os.models import StepSummary
    summary = StepSummary(step="scan")
    summary.warnings.append("Some files could not be scanned")
    summary.warnings.append("PPC matching not available")

    from dataclasses import asdict
    d = asdict(summary)
    assert len(d["warnings"]) == 2
    assert d["warnings"][0] == "Some files could not be scanned"


def test_step_summary_default_values():
    """Test that StepSummary has sensible defaults."""
    from gpdd_os.models import StepSummary
    summary = StepSummary(step="templates")

    from dataclasses import asdict
    d = asdict(summary)
    assert d["step"] == "templates"
    assert d["total_items"] == 0
    assert d["succeeded"] == 0
    assert d["failed"] == 0
    assert d["skipped"] == 0
    assert d["errors"] == []
    assert d["warnings"] == []
    assert d["duration_seconds"] == 0.0

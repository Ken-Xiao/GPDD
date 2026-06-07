from pathlib import Path
import tempfile


def test_data_classification():
    from gpdd_os.security import classify_data, DataClassification
    assert classify_data("fund_records") == DataClassification.CONFIDENTIAL
    assert classify_data("balance_sheets") == DataClassification.RESTRICTED
    assert classify_data("slide_plans") == DataClassification.INTERNAL
    assert classify_data("unknown") == DataClassification.INTERNAL


def test_audit_logger():
    with tempfile.TemporaryDirectory() as d:
        from gpdd_os.security import AuditLogger
        logger = AuditLogger(Path(d) / "audit.jsonl")

        logger.log("analyst_1", "data.read", "project_p1", "fund_records", {"count": 5})
        logger.log("partner_1", "report.approve", "slide_SL-001", "review_decisions")
        logger.log("analyst_1", "data.write", "project_p1", "finding_records", result="success")

        entries = logger.read_log()
        assert len(entries) == 3
        assert entries[0].user == "analyst_1"
        assert entries[1].action == "report.approve"

        by_user = logger.query_by_user("analyst_1")
        assert len(by_user) == 2


def test_permission_checks():
    from gpdd_os.security import check_permission, get_allowed_actions, Role

    assert check_permission(Role.ADMIN, "user.manage") is True
    assert check_permission(Role.ANALYST, "user.manage") is False
    assert check_permission(Role.PARTNER, "report.approve") is True
    assert check_permission(Role.VIEWER, "report.approve") is False
    assert check_permission("分析师", "data.read") is True
    assert check_permission("invalid_role", "data.read") is False

    admin_actions = get_allowed_actions(Role.ADMIN)
    assert len(admin_actions) > 10

    viewer_actions = get_allowed_actions(Role.VIEWER)
    assert len(viewer_actions) == 2


def test_data_access_control():
    from gpdd_os.security import check_data_access, Role

    # RESTRICTED data
    assert check_data_access(Role.ADMIN, "balance_sheets") is True
    assert check_data_access(Role.PARTNER, "balance_sheets") is True
    assert check_data_access(Role.ANALYST, "balance_sheets") is False
    assert check_data_access(Role.VIEWER, "balance_sheets") is False

    # CONFIDENTIAL data
    assert check_data_access(Role.ANALYST, "fund_records") is True
    assert check_data_access(Role.EXTERNAL_ADVISOR, "fund_records") is False

    # INTERNAL data
    assert check_data_access(Role.VIEWER, "slide_plans") is True

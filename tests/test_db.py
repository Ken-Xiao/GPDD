from pathlib import Path
import tempfile

def test_database_roundtrip():
    from gpdd_os.db import GPDDDatabase
    from gpdd_os.models import FundRecord, ProjectRecord, FindingRecord, FileRecord

    with tempfile.TemporaryDirectory() as d:
        db = GPDDDatabase(Path(d) / "test.db")
        db.init_schema()

        # Save and load fund records
        funds = [
            FundRecord("基金A", 100.0, 80.0, 60.0, 10.0, 70.0),
            FundRecord("基金B", 200.0, 150.0, None, None, None),
        ]
        db.save_fund_records("p1", funds)
        loaded = db.load_fund_records("p1")
        assert len(loaded) == 2
        assert loaded[0].fund_name == "基金A"
        assert loaded[0].committed_capital == 100.0

        # Save and load project records
        projects = [ProjectRecord("基金A", "项目X", 20.0, 25.0)]
        db.save_project_records("p1", projects)
        loaded_p = db.load_project_records("p1")
        assert len(loaded_p) == 1
        assert loaded_p[0].project_name == "项目X"

        # Save and load findings
        findings = [FindingRecord("DPI低", "中", "DPI<0.5", "关注", "投资情况", ["f.json"])]
        db.save_finding_records("p1", findings)
        loaded_f = db.load_finding_records("p1")
        assert len(loaded_f) == 1
        assert loaded_f[0].evidence == ["f.json"]

        # Stats
        stats = db.get_project_stats("p1")
        assert stats["fund_records"] == 2
        assert stats["project_records"] == 1

        db.close()


def test_database_empty_project():
    from gpdd_os.db import GPDDDatabase

    with tempfile.TemporaryDirectory() as d:
        db = GPDDDatabase(Path(d) / "test.db")
        db.init_schema()

        funds = db.load_fund_records("nonexistent")
        assert funds == []

        stats = db.get_project_stats("nonexistent")
        assert all(v == 0 for v in stats.values())

        db.close()

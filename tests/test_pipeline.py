import json
import tempfile
from pathlib import Path

from gpdd_os.pipeline import run_step, run_all
from gpdd_os.project_store import create_project, load_project


def _setup_project(tmp: str) -> tuple[Path, str, Path]:
    """Create a project with a minimal data room."""
    tmp_path = Path(tmp)
    root = tmp_path / "projects"
    data_room = tmp_path / "data_room"
    data_room.mkdir(parents=True)
    (data_room / "尽调项目初步资料需求清单.xlsx").write_bytes(b"fake")

    create_project(root, "test-001", "测试", "管理人", str(data_room))
    return root, "test-001", data_room


def test_run_step_scan():
    with tempfile.TemporaryDirectory() as tmp:
        root, pid, _ = _setup_project(tmp)
        run_step(root, pid, "scan")

        project = load_project(root, pid)
        assert project["pipeline_status"]["scan"] == "completed"
        assert (root / pid / "inventory" / "file_inventory.json").exists()


def test_run_step_extract():
    with tempfile.TemporaryDirectory() as tmp:
        root, pid, _ = _setup_project(tmp)
        run_step(root, pid, "scan")
        run_step(root, pid, "extract")

        project = load_project(root, pid)
        assert project["pipeline_status"]["extract"] == "completed"
        assert (root / pid / "extracted" / "fund_records.json").exists()


def test_run_step_calculate():
    with tempfile.TemporaryDirectory() as tmp:
        root, pid, _ = _setup_project(tmp)
        run_step(root, pid, "scan")
        run_step(root, pid, "extract")
        run_step(root, pid, "calculate")

        project = load_project(root, pid)
        assert project["pipeline_status"]["calculate"] == "completed"


def test_run_step_validate():
    with tempfile.TemporaryDirectory() as tmp:
        root, pid, _ = _setup_project(tmp)
        run_step(root, pid, "scan")
        run_step(root, pid, "extract")
        run_step(root, pid, "validate")

        project = load_project(root, pid)
        assert project["pipeline_status"]["validate"] == "completed"
        assert (root / pid / "calculations" / "validation_report.json").exists()


def test_run_step_findings():
    with tempfile.TemporaryDirectory() as tmp:
        root, pid, _ = _setup_project(tmp)
        run_step(root, pid, "scan")
        run_step(root, pid, "extract")
        run_step(root, pid, "findings")

        project = load_project(root, pid)
        assert project["pipeline_status"]["findings"] == "completed"
        assert (root / pid / "findings" / "findings.json").exists()


def test_run_all_completes_core_steps():
    with tempfile.TemporaryDirectory() as tmp:
        root, pid, _ = _setup_project(tmp)
        run_all(root, pid)

        project = load_project(root, pid)
        assert project["pipeline_status"]["scan"] == "completed"
        assert project["pipeline_status"]["extract"] == "completed"
        assert project["pipeline_status"]["findings"] == "completed"
        assert project["pipeline_status"]["validate"] == "completed"

import json
import tempfile
from pathlib import Path

from gpdd_os.cli import main


def test_init_command():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        data_room = tmp_path / "data"
        data_room.mkdir()
        projects_dir = tmp_path / "projects"

        code = main([
            "init",
            "--project-id", "test-001",
            "--project-name", "测试项目",
            "--target-manager", "管理人",
            "--data-room", str(data_room),
            "--projects-dir", str(projects_dir),
        ])

        assert code == 0
        assert (projects_dir / "test-001" / "project.json").exists()
        project = json.loads((projects_dir / "test-001" / "project.json").read_text())
        assert project["project_name"] == "测试项目"


def test_status_command():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        data_room = tmp_path / "data"
        data_room.mkdir()
        projects_dir = tmp_path / "projects"

        main(["init", "--project-id", "test-001", "--project-name", "测试",
              "--target-manager", "管理人", "--data-room", str(data_room),
              "--projects-dir", str(projects_dir)])

        code = main(["status", "--project", "test-001", "--projects-dir", str(projects_dir)])
        assert code == 0


def test_run_command_executes_pipeline():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        data_room = tmp_path / "data"
        data_room.mkdir()
        (data_room / "test.xlsx").write_bytes(b"fake")
        projects_dir = tmp_path / "projects"

        main(["init", "--project-id", "test-001", "--project-name", "测试",
              "--target-manager", "管理人", "--data-room", str(data_room),
              "--projects-dir", str(projects_dir)])

        code = main(["run", "--project", "test-001", "--projects-dir", str(projects_dir)])
        assert code == 0

        project = json.loads((projects_dir / "test-001" / "project.json").read_text())
        assert project["pipeline_status"]["scan"] == "completed"


def test_workbench_command():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        data_room = tmp_path / "data"
        data_room.mkdir()
        projects_dir = tmp_path / "projects"

        main(["init", "--project-id", "test-001", "--project-name", "测试项目WB",
              "--target-manager", "管理人", "--data-room", str(data_room),
              "--projects-dir", str(projects_dir)])
        main(["run", "--project", "test-001", "--projects-dir", str(projects_dir)])

        code = main(["workbench", "--project", "test-001", "--projects-dir", str(projects_dir)])
        assert code == 0
        html_path = projects_dir / "test-001" / "exports" / "unified_workbench.html"
        assert html_path.exists()
        content = html_path.read_text(encoding="utf-8")
        assert "测试项目WB" in content
        assert "GPDD 作业系统" in content

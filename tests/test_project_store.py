from pathlib import Path

from gpdd_os.project_store import (
    PROJECT_SUBDIRS,
    create_project,
    get_project_path,
    list_projects,
    load_project,
    update_pipeline_status,
)


def test_create_project_workspace(tmp_path: Path):
    data_room = tmp_path / "data-room"
    data_room.mkdir()

    project = create_project(
        root=tmp_path / "projects",
        project_id="gc_phase_3",
        project_name="国策三期项目",
        client_name="测试客户",
        target_manager="国汽投资",
        data_room_path=data_room.as_posix(),
        visual_profile="rsm-insurance-results",
        report_language_profile="gpdd-case-style",
    )

    project_dir = tmp_path / "projects" / "gc_phase_3"
    assert project["project_id"] == "gc_phase_3"
    assert project["client_name"] == "测试客户"
    assert project["visual_profile"] == "rsm-insurance-results"
    assert project["pipeline_status"]["scan"] == "pending"
    assert (project_dir / "project.json").exists()
    for subdir in PROJECT_SUBDIRS:
        assert (project_dir / subdir).is_dir()

    loaded = load_project(tmp_path / "projects", "gc_phase_3")
    assert loaded["project_name"] == "国策三期项目"
    assert list_projects(tmp_path / "projects")[0]["project_id"] == "gc_phase_3"

    update_pipeline_status(tmp_path / "projects", "gc_phase_3", "scan", "completed")
    updated = load_project(tmp_path / "projects", "gc_phase_3")
    assert updated["pipeline_status"]["scan"] == "completed"
    assert updated["status"] == "进行中"
    assert get_project_path(tmp_path / "projects", "gc_phase_3", "report") == project_dir / "report"

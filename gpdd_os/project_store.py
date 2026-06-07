from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

PIPELINE_STEPS = [
    "scan",
    "extract",
    "calculate",
    "validate",
    "findings",
    "middleware",
    "templates",
    "slides",
    "plan_slides",
    "workbench",
    "export",
]

PROJECT_SUBDIRS = [
    "data_room",
    "inventory",
    "extracted",
    "calculations",
    "findings",
    "report",
    "slides",
    "reviews",
    "final",
]


def create_project(
    root: Path,
    project_id: str,
    project_name: str,
    client_name: str,
    target_manager: str,
    data_room_path: str,
    target_fund: str = "",
    visual_ref_path: str = "",
    sample_report_paths: list[str] | None = None,
    visual_profile: str = "rsm-insurance-results",
    report_language_profile: str = "gpdd-case-style",
) -> dict[str, Any]:
    project_dir = root / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    for subdir in PROJECT_SUBDIRS:
        (project_dir / subdir).mkdir(exist_ok=True)

    now = datetime.now().isoformat(timespec="seconds")
    project = {
        "project_id": project_id,
        "project_name": project_name,
        "client_name": client_name,
        "target_manager": target_manager,
        "target_fund": target_fund,
        "base_path": project_dir.as_posix(),
        "data_room_path": data_room_path,
        "visual_ref_path": visual_ref_path,
        "sample_report_paths": sample_report_paths or [],
        "visual_profile": visual_profile,
        "report_language_profile": report_language_profile,
        "created_at": now,
        "updated_at": now,
        "status": "已创建",
        "pipeline_status": {step: "pending" for step in PIPELINE_STEPS},
    }
    _save_project(project_dir / "project.json", project)
    return project


def load_project(root: Path, project_id: str) -> dict[str, Any]:
    path = root / project_id / "project.json"
    return json.loads(path.read_text(encoding="utf-8"))


def list_projects(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    projects = []
    for child in sorted(root.iterdir()):
        project_file = child / "project.json"
        if project_file.exists():
            projects.append(json.loads(project_file.read_text(encoding="utf-8")))
    return projects


def update_pipeline_status(root: Path, project_id: str, step: str, status: str) -> None:
    project = load_project(root, project_id)
    if step not in project["pipeline_status"]:
        raise ValueError(f"未知管线步骤: {step}")
    project["pipeline_status"][step] = status
    project["updated_at"] = datetime.now().isoformat(timespec="seconds")
    statuses = set(project["pipeline_status"].values())
    if statuses == {"completed"}:
        project["status"] = "已完成"
    elif "in_progress" in statuses or "completed" in statuses:
        project["status"] = "进行中"
    _save_project(root / project_id / "project.json", project)


def get_project_path(root: Path, project_id: str, subdir: str) -> Path:
    if subdir not in PROJECT_SUBDIRS:
        raise ValueError(f"未知项目目录: {subdir}")
    return root / project_id / subdir


def _save_project(path: Path, project: dict[str, Any]) -> None:
    path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")

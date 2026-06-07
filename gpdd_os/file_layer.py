from __future__ import annotations

from pathlib import Path

from gpdd_os.models import FileRecord


BUCKET_RULES: tuple[tuple[str, str], ...] = (
    ("资料需求", "PPC与资料需求清单"),
    ("PPC", "PPC与资料需求清单"),
    ("项目分红退出", "项目交易证据"),
    ("退出回单", "项目交易证据"),
    ("股权转让", "项目交易证据"),
    ("组织架构", "管理人基础资料"),
    ("股权", "管理人基础资料"),
    ("核心成员", "管理人基础资料"),
    ("薪酬", "管理人基础资料"),
    ("管理制度", "制度与治理文件"),
    ("董事会", "制度与治理文件"),
    ("股东会", "制度与治理文件"),
    ("合伙协议", "基金法律文件"),
    ("托管协议", "基金法律文件"),
    ("资本账户", "基金法律文件"),
    ("分配", "基金法律文件"),
    ("基金运营报告", "基金运营资料"),
    ("投后管理报告", "基金运营资料"),
    ("储备项目", "基金运营资料"),
    ("财务报表", "财务资料"),
    ("审计报告", "财务资料"),
    ("余额表", "财务资料"),
    ("序时账", "财务资料"),
    ("银行账户", "财务资料"),
    ("收入", "财务资料"),
    ("管理费", "财务资料"),
)


def classify_file(path: Path) -> str:
    normalized = str(path).replace("\\", "/")
    for keyword, bucket in BUCKET_RULES:
        if keyword in normalized:
            return bucket
    return "其他资料"


def scan_data_room(root: Path) -> list[FileRecord]:
    records: list[FileRecord] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative_path = path.relative_to(root).as_posix()
        records.append(
            FileRecord(
                relative_path=relative_path,
                file_name=path.name,
                extension=path.suffix.lower(),
                file_bucket=classify_file(Path(relative_path)),
                size_bytes=path.stat().st_size,
            )
        )
    return records


def match_ppc_items(request_items: list[str], files: list[FileRecord]) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for item in request_items:
        matched = [
            record.relative_path
            for record in files
            if item in record.relative_path or item in record.file_name
        ]
        result[item] = {
            "状态": "已收到" if matched else "缺失",
            "匹配文件": matched,
        }
    return result

from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from gpdd_os.models import ReportSection

TEXT_NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
STANDARD_SECTION_TITLES = [
    "报告摘要",
    "交易背景",
    "目标基金管理人基本情况",
    "目标基金管理人投资情况",
    "拟设立基金情况",
    "重要事项",
    "重要信息",
    "附录",
]


def extract_slide_texts(path: Path) -> list[dict[str, object]]:
    slides: list[dict[str, object]] = []
    with ZipFile(path) as archive:
        slide_names = sorted(
            [name for name in archive.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml")],
            key=lambda name: int("".join(filter(str.isdigit, Path(name).stem))),
        )
        for index, slide_name in enumerate(slide_names, start=1):
            root = ET.fromstring(archive.read(slide_name))
            texts = [node.text.strip() for node in root.findall(".//a:t", TEXT_NS) if node.text and node.text.strip()]
            slides.append({"页码": index, "文本": texts})
    return slides


def infer_sections_from_slide_texts(slides: list[dict[str, object]]) -> list[ReportSection]:
    joined = "\n".join("\n".join(slide["文本"]) for slide in slides)
    sections: list[ReportSection] = []
    for title in STANDARD_SECTION_TITLES:
        if title in joined:
            sections.append(ReportSection(section_id=f"S{len(sections) + 1}", title=title, bullets=[]))
    return sections

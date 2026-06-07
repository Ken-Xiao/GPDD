from __future__ import annotations

from gpdd_os.models import FindingRecord, FundRecord, ProjectRecord
from gpdd_os.report_models import EvidenceRef, ReportModule, ReportSection


SECTION_DEFINITIONS = [
    ("S1", "报告摘要", 1),
    ("S2", "目标基金管理人基本情况", 2),
    ("S3", "目标基金管理人投资情况", 3),
    ("S4", "财务信息", 4),
    ("S5", "附录", 5),
]


def _evidence(evidence_id: str, pointer: str, description: str) -> EvidenceRef:
    return EvidenceRef(
        evidence_id=evidence_id,
        source_file="fund_project_records.json",
        source_pointer=pointer,
        description=description,
        confidence=0.85,
    )


def _build_fund_module(funds: list[FundRecord]) -> ReportModule:
    facts = []
    metrics = {"fund_count": len(funds)}
    for f in funds:
        line = f.fund_name
        if f.committed_capital is not None:
            line += f"，认缴规模 {f.committed_capital}"
        facts.append(line)

    return ReportModule(
        module_id="M-fund-perf",
        section_id="S3",
        module_type="fund_performance",
        title="在管基金业绩概览",
        claim=f"共识别 {len(funds)} 只在管基金" if funds else "暂无基金数据",
        facts=facts,
        metrics=metrics,
        evidence_refs=[_evidence("E-fund", "funds[*]", "基金业绩抽取结果")],
        source_files=["fund_project_records.json"],
        confidence=0.85,
        include_rule="recommended_include",
    )


def _build_project_module(projects: list[ProjectRecord]) -> ReportModule:
    facts = []
    metrics = {"project_count": len(projects)}
    for p in projects:
        line = f"{p.project_name}（{p.fund_name}）"
        if p.investment_amount is not None:
            line += f"，投资 {p.investment_amount}"
        facts.append(line)

    return ReportModule(
        module_id="M-proj-portfolio",
        section_id="S3",
        module_type="project_portfolio",
        title="投资项目概览",
        claim=f"共 {len(projects)} 个投资项目" if projects else "暂无项目数据",
        facts=facts,
        metrics=metrics,
        evidence_refs=[_evidence("E-proj", "projects[*]", "项目业绩抽取结果")],
        source_files=["fund_project_records.json"],
        confidence=0.85,
        include_rule="recommended_include",
    )


def _build_finding_modules(findings: list[FindingRecord]) -> list[ReportModule]:
    modules = []
    for i, f in enumerate(findings):
        modules.append(ReportModule(
            module_id=f"M-finding-{i+1}",
            section_id="S3",
            module_type="risk_finding",
            title=f.title,
            claim=f.basis,
            facts=[f.basis],
            findings=[f.recommendation],
            evidence_refs=[_evidence(f"E-finding-{i+1}", f"findings[{i}]", f.title)],
            source_files=f.evidence if f.evidence else ["fund_project_records.json"],
            confidence=0.75,
            include_rule="recommended_include",
        ))
    return modules


def _build_summary_module(funds: list[FundRecord], projects: list[ProjectRecord], findings: list[FindingRecord]) -> ReportModule:
    facts = []
    if funds:
        facts.append(f"共识别 {len(funds)} 只在管基金")
    if projects:
        facts.append(f"共 {len(projects)} 个投资项目")
    if findings:
        facts.append(f"系统识别 {len(findings)} 项风险发现")

    return ReportModule(
        module_id="M-summary",
        section_id="S1",
        module_type="executive_summary",
        title="报告摘要",
        claim="系统基于已有资料的初步分析摘要" if facts else "暂无足够数据生成摘要",
        facts=facts,
        findings=[f.title for f in findings],
        include_rule="recommended_include" if facts else "review_required",
    )


def _build_appendix_module(funds: list[FundRecord], projects: list[ProjectRecord]) -> ReportModule:
    facts = []
    if funds:
        facts.append(f"基金明细表（{len(funds)} 条）")
    if projects:
        facts.append(f"项目明细表（{len(projects)} 条）")

    return ReportModule(
        module_id="M-appendix",
        section_id="S5",
        module_type="appendix_table",
        title="附录数据明细",
        claim="抽取数据汇总表",
        facts=facts,
        include_rule="recommended_include" if facts else "review_required",
    )


def build_report_middleware(
    funds: list[FundRecord],
    projects: list[ProjectRecord],
    findings: list[FindingRecord],
) -> list[ReportSection]:
    sections = []

    for section_id, section_name, order in SECTION_DEFINITIONS:
        modules: list[ReportModule] = []

        if section_name == "报告摘要":
            if funds or projects or findings:
                modules.append(_build_summary_module(funds, projects, findings))

        elif section_name == "目标基金管理人投资情况":
            if funds:
                modules.append(_build_fund_module(funds))
            if projects:
                modules.append(_build_project_module(projects))
            modules.extend(_build_finding_modules(findings))

        elif section_name == "附录":
            if funds or projects:
                modules.append(_build_appendix_module(funds, projects))

        sections.append(ReportSection(
            section_id=section_id,
            section_name=section_name,
            section_order=order,
            modules=modules,
        ))

    return sections

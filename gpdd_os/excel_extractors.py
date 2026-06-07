from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl


def _cell_value(value: Any) -> Any:
    if value is None:
        return ""
    return value


def _row_values(row: tuple[Any, ...]) -> list[Any]:
    values = [_cell_value(value) for value in row]
    while values and values[-1] == "":
        values.pop()
    return values


def extract_workbook_summary(path: Path, max_rows: int = 5, max_cols: int = 12) -> dict[str, object]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=False)
    try:
        preview: dict[str, list[list[Any]]] = {}
        for sheet in workbook.worksheets:
            rows: list[list[Any]] = []
            for row in sheet.iter_rows(max_row=max_rows, max_col=max_cols, values_only=True):
                rows.append(_row_values(row))
            preview[sheet.title] = rows
        return {
            "文件名": path.name,
            "工作表": workbook.sheetnames,
            "预览": preview,
        }
    finally:
        workbook.close()


from gpdd_os.models import FundRecord, ProjectRecord, BalanceSheetRecord, IncomeStatementRecord, CashFlowRecord


# --- Sheet name keyword matching ---

FUND_SHEET_KEYWORDS = [
    ("在管基金业绩",),  # exact match first
    ("基金", "业绩"),
    ("fund", "performance"),
    ("在管基金",),
    ("基金概览",),
    ("基金业绩",),
]

PROJECT_SHEET_KEYWORDS = [
    ("投资项目业绩",),  # exact match first
    ("项目", "业绩"),
    ("投资项目",),
    ("project",),
    ("portfolio",),
    ("被投项目",),
    ("项目概览",),
]


# --- Fuzzy column matching ---

COLUMN_ALIASES: dict[str, list[str]] = {
    "基金名称": ["Fund Name", "基金全称", "基金简称", "产品名称"],
    "基金规模": ["Fund Size", "基金总规模", "认缴规模", "目标规模", "募集规模"],
    "实缴金额": ["Paid-in", "实缴出资", "实缴资本", "已缴金额", "到位金额"],
    "已投金额": ["Invested", "投资金额合计", "已投资金额", "累计投资"],
    "已分配": ["Distributed", "累计分配", "已分配金额", "分配金额", "累计回款"],
    "NAV": ["净值", "基金净值", "Net Asset Value", "资产净值"],
    "项目名称": ["Project Name", "被投企业", "投资标的", "公司名称", "企业名称"],
    "投资金额": ["Investment Amount", "投资成本", "投资本金", "出资金额"],
    "最新账面价值": ["Fair Value", "公允价值", "账面价值", "最新估值", "当前价值"],
    "在管基金": ["Fund", "所属基金", "基金", "归属基金"],
}


def _edit_distance(a: str, b: str) -> int:
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, n + 1):
            temp = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (0 if a[i - 1] == b[j - 1] else 1))
            prev = temp
    return dp[n]


def fuzzy_match_column(raw_name: str) -> str | None:
    """Match a raw column name to a canonical name using aliases and edit distance."""
    normalized = raw_name.strip()
    if not normalized:
        return None

    # Exact match to canonical name
    if normalized in COLUMN_ALIASES:
        return normalized

    # Alias match (case-insensitive)
    for canonical, aliases in COLUMN_ALIASES.items():
        lower_aliases = [a.lower() for a in aliases]
        if normalized in aliases or normalized.lower() in lower_aliases:
            return canonical

    # Edit distance fuzzy match
    best_match: str | None = None
    best_distance = float("inf")
    for canonical, aliases in COLUMN_ALIASES.items():
        for candidate in [canonical] + aliases:
            dist = _edit_distance(normalized, candidate)
            threshold = max(1, len(candidate) // 3)
            if dist < best_distance and dist <= threshold:
                best_distance = dist
                best_match = canonical

    return best_match


def _header_index(row: tuple[Any, ...]) -> dict[str, int]:
    """Build header index, trying fuzzy match for unrecognized columns."""
    raw_index: dict[str, int] = {}
    for index, value in enumerate(row):
        if value in (None, ""):
            continue
        col_name = str(value).strip()
        # Try fuzzy match to canonical name
        canonical = fuzzy_match_column(col_name)
        if canonical:
            raw_index[canonical] = index
        else:
            raw_index[col_name] = index
    return raw_index


def _number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _find_candidate_sheets(workbook, keyword_groups: list[tuple[str, ...]]) -> list:
    """Find sheets whose name contains all keywords in any group."""
    candidates = []
    for sheet in workbook.worksheets:
        name_lower = sheet.title.lower()
        for kw_group in keyword_groups:
            if all(kw.lower() in name_lower for kw in kw_group):
                candidates.append(sheet)
                break
    return candidates


def _detect_header_row(sheet, target_columns: list[str], max_scan_rows: int = 15) -> tuple[int, dict[str, int]] | None:
    """Scan first N rows to find a row containing >= 2 recognizable column names.
    Returns (row_index, header_map) or None.
    """
    rows = list(sheet.iter_rows(max_row=max_scan_rows, values_only=True))
    best_match = None
    best_count = 0

    for row_idx, row in enumerate(rows):
        headers = _header_index(row)
        matched = sum(1 for col in target_columns if col in headers)
        if matched > best_count and matched >= 2:
            best_count = matched
            best_match = (row_idx, headers)

    return best_match


def extract_fund_and_project_records(path: Path) -> tuple[list[FundRecord], list[ProjectRecord]]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        funds: list[FundRecord] = []
        projects: list[ProjectRecord] = []

        # Find fund sheets
        fund_sheets = _find_candidate_sheets(workbook, FUND_SHEET_KEYWORDS)
        fund_target_cols = ["基金名称", "基金规模", "实缴金额", "已投金额", "已分配", "NAV"]

        for sheet in fund_sheets:
            result = _detect_header_row(sheet, fund_target_cols)
            if result is None:
                continue
            row_idx, headers = result
            if "基金名称" not in headers:
                continue

            rows = list(sheet.iter_rows(values_only=True))
            for data_row in rows[row_idx + 1 :]:
                fund_name = data_row[headers["基金名称"]] if headers["基金名称"] < len(data_row) else None
                if not fund_name:
                    continue
                funds.append(FundRecord(
                    fund_name=str(fund_name).strip(),
                    committed_capital=_number(data_row[headers["基金规模"]]) if "基金规模" in headers and headers["基金规模"] < len(data_row) else None,
                    paid_in_capital=_number(data_row[headers["实缴金额"]]) if "实缴金额" in headers and headers["实缴金额"] < len(data_row) else None,
                    invested_amount=_number(data_row[headers["已投金额"]]) if "已投金额" in headers and headers["已投金额"] < len(data_row) else None,
                    distributed_amount=_number(data_row[headers["已分配"]]) if "已分配" in headers and headers["已分配"] < len(data_row) else None,
                    nav=_number(data_row[headers["NAV"]]) if "NAV" in headers and headers["NAV"] < len(data_row) else None,
                ))
            if funds:
                break  # Stop after first successful sheet

        # Find project sheets
        project_sheets = _find_candidate_sheets(workbook, PROJECT_SHEET_KEYWORDS)
        project_target_cols = ["项目名称", "投资金额", "最新账面价值", "在管基金"]

        for sheet in project_sheets:
            result = _detect_header_row(sheet, project_target_cols)
            if result is None:
                continue
            row_idx, headers = result
            if "项目名称" not in headers:
                continue

            rows = list(sheet.iter_rows(values_only=True))
            for data_row in rows[row_idx + 1 :]:
                project_name = data_row[headers["项目名称"]] if headers["项目名称"] < len(data_row) else None
                if not project_name:
                    continue
                projects.append(ProjectRecord(
                    fund_name=str(data_row[headers["在管基金"]]).strip() if "在管基金" in headers and headers["在管基金"] < len(data_row) else "",
                    project_name=str(project_name).strip(),
                    investment_amount=_number(data_row[headers["投资金额"]]) if "投资金额" in headers and headers["投资金额"] < len(data_row) else None,
                    latest_value=_number(data_row[headers["最新账面价值"]]) if "最新账面价值" in headers and headers["最新账面价值"] < len(data_row) else None,
                ))
            if projects:
                break

        return funds, projects
    finally:
        workbook.close()


# --- Financial Statement Extraction ---

FINANCIAL_COLUMN_ALIASES: dict[str, list[str]] = {
    "总资产": ["Total Assets", "资产合计", "资产总计", "资产总额"],
    "总负债": ["Total Liabilities", "负债合计", "负债总计", "负债总额"],
    "所有者权益": ["Owners Equity", "净资产", "股东权益", "权益合计", "所有者权益合计"],
    "流动资产": ["Current Assets", "流动资产合计"],
    "非流动资产": ["Non-current Assets", "非流动资产合计"],
    "流动负债": ["Current Liabilities", "流动负债合计"],
    "非流动负债": ["Non-current Liabilities", "非流动负债合计"],
    "货币资金": ["Cash", "现金", "银行存款", "Cash and Equivalents"],
    "应收账款": ["Receivables", "应收款项", "Accounts Receivable"],
    "营业收入": ["Revenue", "收入合计", "主营业务收入", "营业总收入"],
    "营业成本": ["Cost of Revenue", "主营业务成本", "营业总成本"],
    "营业利润": ["Operating Income", "Operating Profit"],
    "净利润": ["Net Income", "Net Profit", "利润总额"],
    "管理费收入": ["Management Fee", "管理费", "基金管理费"],
    "业绩报酬": ["Carried Interest", "超额收益", "业绩提成"],
    "经营活动现金流": ["Operating Cash Flow", "经营活动产生的现金流量净额"],
    "投资活动现金流": ["Investing Cash Flow", "投资活动产生的现金流量净额"],
    "筹资活动现金流": ["Financing Cash Flow", "筹资活动产生的现金流量净额"],
    "现金净增加额": ["Net Cash Flow", "现金及现金等价物净增加额"],
}

FINANCIAL_SHEET_KEYWORDS = [
    ("资产负债",),
    ("balance", "sheet"),
    ("利润",),
    ("income",),
    ("损益",),
    ("现金流",),
    ("cash", "flow"),
    ("财务报表",),
    ("financial", "statement"),
]


def _fuzzy_match_financial(label: str, aliases: dict[str, list[str]]) -> str | None:
    """Match a row label to a canonical financial term."""
    normalized = label.strip().replace(" ", "")
    if not normalized:
        return None
    for canonical, alias_list in aliases.items():
        if normalized == canonical or normalized in alias_list:
            return canonical
        for alias in alias_list:
            if normalized.lower() == alias.lower():
                return canonical
        # Substring match for financial terms
        if len(normalized) >= 3:
            if canonical in normalized or normalized in canonical:
                return canonical
    return None


def extract_financial_statements(path: Path) -> tuple[list[BalanceSheetRecord], list[IncomeStatementRecord], list[CashFlowRecord]]:
    """Extract financial statement data from Excel workbook."""
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        balance_sheets: list[BalanceSheetRecord] = []
        income_statements: list[IncomeStatementRecord] = []
        cash_flows: list[CashFlowRecord] = []

        # Merge financial aliases into the fuzzy matcher temporarily
        all_aliases = {**COLUMN_ALIASES, **FINANCIAL_COLUMN_ALIASES}

        for sheet in workbook.worksheets:
            name_lower = sheet.title.lower()
            rows = list(sheet.iter_rows(max_row=50, values_only=True))

            # Detect if this is a financial statement sheet
            is_balance = any(all(kw.lower() in name_lower for kw in grp) for grp in [("资产负债",), ("balance", "sheet")])
            is_income = any(all(kw.lower() in name_lower for kw in grp) for grp in [("利润",), ("income",), ("损益",)])
            is_cashflow = any(all(kw.lower() in name_lower for kw in grp) for grp in [("现金流",), ("cash", "flow")])

            if not (is_balance or is_income or is_cashflow):
                continue

            # Try to find header and data
            # Financial statements often have a vertical layout (row labels in col A, values in col B, C, ...)
            # Or horizontal layout like regular tables
            # We'll try the vertical approach for financial statements

            row_data: dict[str, float | None] = {}
            for row in rows:
                if not row or not row[0]:
                    continue
                label = str(row[0]).strip()
                # Try to match the label
                canonical = _fuzzy_match_financial(label, all_aliases)
                if canonical and len(row) > 1:
                    val = _number(row[1]) if row[1] is not None else _number(row[2] if len(row) > 2 else None)
                    if val is not None:
                        row_data[canonical] = val

            if is_balance and row_data:
                balance_sheets.append(BalanceSheetRecord(
                    entity_name=sheet.title,
                    period="",
                    total_assets=row_data.get("总资产"),
                    total_liabilities=row_data.get("总负债"),
                    owners_equity=row_data.get("所有者权益"),
                    current_assets=row_data.get("流动资产"),
                    non_current_assets=row_data.get("非流动资产"),
                    current_liabilities=row_data.get("流动负债"),
                    non_current_liabilities=row_data.get("非流动负债"),
                    cash_and_equivalents=row_data.get("货币资金"),
                    receivables=row_data.get("应收账款"),
                    source_file=path.name,
                ))
            elif is_income and row_data:
                income_statements.append(IncomeStatementRecord(
                    entity_name=sheet.title,
                    period="",
                    revenue=row_data.get("营业收入"),
                    cost_of_revenue=row_data.get("营业成本"),
                    operating_income=row_data.get("营业利润"),
                    net_income=row_data.get("净利润"),
                    management_fee_income=row_data.get("管理费收入"),
                    carried_interest=row_data.get("业绩报酬"),
                    source_file=path.name,
                ))
            elif is_cashflow and row_data:
                cash_flows.append(CashFlowRecord(
                    entity_name=sheet.title,
                    period="",
                    operating_cash_flow=row_data.get("经营活动现金流"),
                    investing_cash_flow=row_data.get("投资活动现金流"),
                    financing_cash_flow=row_data.get("筹资活动现金流"),
                    net_cash_flow=row_data.get("现金净增加额"),
                    source_file=path.name,
                ))

        return balance_sheets, income_statements, cash_flows
    finally:
        workbook.close()

"""Optional SQLite persistence layer for GPDD.

Usage:
    from gpdd_os.db import GPDDDatabase

    db = GPDDDatabase("path/to/gpdd.db")
    db.init_schema()
    db.save_fund_records("project_id", fund_records)
    funds = db.load_fund_records("project_id")
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Any

from gpdd_os.models import (
    BalanceSheetRecord,
    CashFlowRecord,
    FileRecord,
    FindingRecord,
    FundRecord,
    IncomeStatementRecord,
    ProjectRecord,
)


SCHEMA_VERSION = 1

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    project_name TEXT NOT NULL,
    client_name TEXT NOT NULL,
    target_manager TEXT NOT NULL,
    data_room_path TEXT,
    config_json TEXT,
    created_at TEXT,
    updated_at TEXT,
    status TEXT DEFAULT '已创建'
);

CREATE TABLE IF NOT EXISTS file_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    file_name TEXT NOT NULL,
    extension TEXT,
    file_bucket TEXT,
    size_bytes INTEGER,
    parse_status TEXT DEFAULT '待解析',
    matched_ppc_item TEXT,
    UNIQUE(project_id, relative_path)
);

CREATE TABLE IF NOT EXISTS fund_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    fund_name TEXT NOT NULL,
    committed_capital REAL,
    paid_in_capital REAL,
    invested_amount REAL,
    distributed_amount REAL,
    nav REAL,
    source_file TEXT
);

CREATE TABLE IF NOT EXISTS project_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    fund_name TEXT,
    project_name TEXT NOT NULL,
    investment_amount REAL,
    latest_value REAL,
    distributed_amount REAL,
    source_file TEXT
);

CREATE TABLE IF NOT EXISTS finding_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    risk_level TEXT,
    basis TEXT,
    recommendation TEXT,
    related_section TEXT,
    evidence_json TEXT
);

CREATE TABLE IF NOT EXISTS balance_sheets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    entity_name TEXT,
    period TEXT,
    total_assets REAL,
    total_liabilities REAL,
    owners_equity REAL,
    current_assets REAL,
    non_current_assets REAL,
    current_liabilities REAL,
    non_current_liabilities REAL,
    cash_and_equivalents REAL,
    receivables REAL,
    source_file TEXT
);

CREATE TABLE IF NOT EXISTS income_statements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    entity_name TEXT,
    period TEXT,
    revenue REAL,
    cost_of_revenue REAL,
    gross_profit REAL,
    operating_expenses REAL,
    operating_income REAL,
    net_income REAL,
    management_fee_income REAL,
    carried_interest REAL,
    source_file TEXT
);

CREATE TABLE IF NOT EXISTS cash_flows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    entity_name TEXT,
    period TEXT,
    operating_cash_flow REAL,
    investing_cash_flow REAL,
    financing_cash_flow REAL,
    net_cash_flow REAL,
    beginning_cash REAL,
    ending_cash REAL,
    source_file TEXT
);

CREATE TABLE IF NOT EXISTS pipeline_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    step TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    started_at TEXT,
    completed_at TEXT,
    summary_json TEXT,
    UNIQUE(project_id, step)
);
"""


class GPDDDatabase:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._conn: sqlite3.Connection | None = None

    def _connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
        return self._conn

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def init_schema(self) -> None:
        conn = self._connect()
        conn.executescript(SCHEMA_SQL)
        conn.execute("INSERT OR IGNORE INTO schema_version VALUES (?)", (SCHEMA_VERSION,))
        conn.commit()

    # --- Fund records ---
    def save_fund_records(self, project_id: str, records: list[FundRecord]) -> int:
        conn = self._connect()
        count = 0
        for r in records:
            conn.execute(
                "INSERT INTO fund_records (project_id, fund_name, committed_capital, paid_in_capital, invested_amount, distributed_amount, nav) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (project_id, r.fund_name, r.committed_capital, r.paid_in_capital, r.invested_amount, r.distributed_amount, r.nav),
            )
            count += 1
        conn.commit()
        return count

    def load_fund_records(self, project_id: str) -> list[FundRecord]:
        conn = self._connect()
        rows = conn.execute("SELECT * FROM fund_records WHERE project_id = ?", (project_id,)).fetchall()
        return [FundRecord(
            fund_name=r["fund_name"],
            committed_capital=r["committed_capital"],
            paid_in_capital=r["paid_in_capital"],
            invested_amount=r["invested_amount"],
            distributed_amount=r["distributed_amount"],
            nav=r["nav"],
        ) for r in rows]

    # --- Project records ---
    def save_project_records(self, project_id: str, records: list[ProjectRecord]) -> int:
        conn = self._connect()
        count = 0
        for r in records:
            conn.execute(
                "INSERT INTO project_records (project_id, fund_name, project_name, investment_amount, latest_value, distributed_amount) VALUES (?, ?, ?, ?, ?, ?)",
                (project_id, r.fund_name, r.project_name, r.investment_amount, r.latest_value, r.distributed_amount),
            )
            count += 1
        conn.commit()
        return count

    def load_project_records(self, project_id: str) -> list[ProjectRecord]:
        conn = self._connect()
        rows = conn.execute("SELECT * FROM project_records WHERE project_id = ?", (project_id,)).fetchall()
        return [ProjectRecord(
            fund_name=r["fund_name"],
            project_name=r["project_name"],
            investment_amount=r["investment_amount"],
            latest_value=r["latest_value"],
            distributed_amount=r["distributed_amount"],
        ) for r in rows]

    # --- Finding records ---
    def save_finding_records(self, project_id: str, records: list[FindingRecord]) -> int:
        conn = self._connect()
        count = 0
        for r in records:
            conn.execute(
                "INSERT INTO finding_records (project_id, title, risk_level, basis, recommendation, related_section, evidence_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (project_id, r.title, r.risk_level, r.basis, r.recommendation, r.related_section, json.dumps(r.evidence, ensure_ascii=False)),
            )
            count += 1
        conn.commit()
        return count

    def load_finding_records(self, project_id: str) -> list[FindingRecord]:
        conn = self._connect()
        rows = conn.execute("SELECT * FROM finding_records WHERE project_id = ?", (project_id,)).fetchall()
        return [FindingRecord(
            title=r["title"],
            risk_level=r["risk_level"],
            basis=r["basis"],
            recommendation=r["recommendation"],
            related_section=r["related_section"],
            evidence=json.loads(r["evidence_json"]) if r["evidence_json"] else [],
        ) for r in rows]

    # --- File records ---
    def save_file_records(self, project_id: str, records: list[FileRecord]) -> int:
        conn = self._connect()
        count = 0
        for r in records:
            conn.execute(
                "INSERT OR REPLACE INTO file_records (project_id, relative_path, file_name, extension, file_bucket, size_bytes, parse_status, matched_ppc_item) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (project_id, r.relative_path, r.file_name, r.extension, r.file_bucket, r.size_bytes, r.parse_status, r.matched_ppc_item),
            )
            count += 1
        conn.commit()
        return count

    # --- Query helpers ---
    def get_project_stats(self, project_id: str) -> dict[str, int]:
        conn = self._connect()
        stats = {}
        for table in ["file_records", "fund_records", "project_records", "finding_records", "balance_sheets", "income_statements", "cash_flows"]:
            count = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE project_id = ?", (project_id,)).fetchone()[0]
            stats[table] = count
        return stats

    def clear_project_data(self, project_id: str, table: str) -> int:
        conn = self._connect()
        result = conn.execute(f"DELETE FROM {table} WHERE project_id = ?", (project_id,))
        conn.commit()
        return result.rowcount

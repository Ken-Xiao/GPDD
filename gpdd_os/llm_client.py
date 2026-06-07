"""LLM client abstraction for GPDD.

Provides a clean interface for AI-assisted analysis. Currently implements
a mock client; can be swapped with real LLM backends (OpenAI, Anthropic, etc.)
in Phase 3.

Usage:
    from gpdd_os.llm_client import get_llm_client

    client = get_llm_client()
    result = client.analyze_text("分析以下财务数据...", context={"funds": [...]})
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class LLMResponse:
    """Standard response from LLM calls."""
    content: str
    model: str = ""
    usage: dict[str, int] = field(default_factory=dict)  # tokens_in, tokens_out
    metadata: dict[str, Any] = field(default_factory=dict)
    success: bool = True
    error: str = ""


class LLMClient(ABC):
    """Abstract base class for LLM integrations."""

    @abstractmethod
    def analyze_text(self, prompt: str, context: dict[str, Any] | None = None) -> LLMResponse:
        """Send a text analysis prompt to the LLM.

        Args:
            prompt: The analysis instruction.
            context: Optional structured data to include with the prompt.
        """
        ...

    @abstractmethod
    def classify(self, text: str, categories: list[str]) -> LLMResponse:
        """Classify text into one of the given categories."""
        ...

    @abstractmethod
    def extract_structured(self, text: str, schema: dict[str, Any]) -> LLMResponse:
        """Extract structured data from text according to a schema."""
        ...

    @abstractmethod
    def summarize(self, text: str, max_length: int = 200) -> LLMResponse:
        """Summarize text to the specified max character length."""
        ...

    @abstractmethod
    def compare_documents(self, doc_a: str, doc_b: str, focus: str = "") -> LLMResponse:
        """Compare two documents and highlight differences."""
        ...


class MockLLMClient(LLMClient):
    """Mock LLM client for testing and Phase 1/2 development."""

    def __init__(self, model_name: str = "mock-v1"):
        self.model_name = model_name
        self.call_log: list[dict[str, Any]] = []

    def _log_call(self, method: str, **kwargs) -> None:
        self.call_log.append({"method": method, **kwargs})

    def analyze_text(self, prompt: str, context: dict[str, Any] | None = None) -> LLMResponse:
        self._log_call("analyze_text", prompt=prompt[:100])
        return LLMResponse(
            content="[Mock LLM] 分析结果：基于提供的数据，建议进一步审查相关指标。",
            model=self.model_name,
            usage={"tokens_in": len(prompt), "tokens_out": 50},
        )

    def classify(self, text: str, categories: list[str]) -> LLMResponse:
        self._log_call("classify", text=text[:50], categories=categories)
        category = categories[0] if categories else "未分类"
        return LLMResponse(
            content=category,
            model=self.model_name,
            usage={"tokens_in": len(text), "tokens_out": len(category)},
        )

    def extract_structured(self, text: str, schema: dict[str, Any]) -> LLMResponse:
        self._log_call("extract_structured", text=text[:50])
        # Return empty structure matching schema keys
        result = {key: "" for key in schema.get("properties", {}).keys()}
        return LLMResponse(
            content=json.dumps(result, ensure_ascii=False),
            model=self.model_name,
            usage={"tokens_in": len(text), "tokens_out": 50},
        )

    def summarize(self, text: str, max_length: int = 200) -> LLMResponse:
        self._log_call("summarize", text_length=len(text))
        summary = text[:max_length] if len(text) > max_length else text
        return LLMResponse(
            content=f"[摘要] {summary}",
            model=self.model_name,
            usage={"tokens_in": len(text), "tokens_out": len(summary)},
        )

    def compare_documents(self, doc_a: str, doc_b: str, focus: str = "") -> LLMResponse:
        self._log_call("compare_documents", len_a=len(doc_a), len_b=len(doc_b))
        return LLMResponse(
            content="[Mock LLM] 文档比对：两份文档在关键数据上基本一致，细节差异需人工确认。",
            model=self.model_name,
            usage={"tokens_in": len(doc_a) + len(doc_b), "tokens_out": 50},
        )


# --- Client registry ---

_registered_clients: dict[str, type[LLMClient]] = {
    "mock": MockLLMClient,
}

_active_client: LLMClient | None = None


def register_client(name: str, client_class: type[LLMClient]) -> None:
    """Register a new LLM client implementation."""
    _registered_clients[name] = client_class


def get_llm_client(client_name: str = "mock", **kwargs) -> LLMClient:
    """Get or create an LLM client instance.

    Args:
        client_name: Name of the registered client (default: "mock").
        **kwargs: Additional arguments passed to the client constructor.
    """
    global _active_client
    if _active_client is None or (hasattr(_active_client, 'model_name') and kwargs):
        client_class = _registered_clients.get(client_name)
        if client_class is None:
            raise ValueError(f"Unknown LLM client: {client_name}. Available: {list(_registered_clients.keys())}")
        _active_client = client_class(**kwargs)
    return _active_client


def reset_client() -> None:
    """Reset the active client (useful for testing)."""
    global _active_client
    _active_client = None

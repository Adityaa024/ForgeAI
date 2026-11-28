"""ForgeAI configuration management."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """LLM provider configuration."""
    provider: str = Field(default="auto", description="LLM provider: auto, openai, gemini, groq, ollama, openrouter, offline")
    api_key: Optional[str] = Field(default=None, description="API key (from env)")
    base_url: str = Field(default="https://api.openai.com/v1", description="API base URL")
    ollama_base_url: str = Field(default="http://localhost:11434", description="Ollama server URL")
    model: str = Field(default="gpt-4o-mini", description="Model name for agent generation")
    judge_model: str = Field(default="gpt-4o-mini", description="Model name for judging")
    embedding_model: Optional[str] = Field(default=None, description="Optional embedding model")
    is_thinking_model: bool = Field(default=False, description="Pass think=False on Ollama reasoning models")
    max_retries: int = Field(default=3, ge=1, le=10)
    timeout: int = Field(default=60, ge=5, le=300)
    max_tokens: int = Field(default=4096, ge=256, le=16384)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    primary_project_alias: str = Field(default="gcp_project_primary", description="GCP project or org quota alias for primary credential")
    fallback_endpoints: list[dict[str, Any]] = Field(default_factory=list, description="Ordered backup OpenAI-compatible endpoints")


class RetrievalConfig(BaseModel):
    """Retrieval configuration."""
    method: str = Field(default="hybrid", description="fts5, tfidf, hybrid")
    top_k: int = Field(default=5, ge=1, le=20)
    chunk_size: int = Field(default=512, ge=100, le=2000)
    chunk_overlap: int = Field(default=64, ge=0, le=500)
    hybrid_alpha: float = Field(default=0.5, ge=0.0, le=1.0, description="0=pure lexical FTS5, 1=pure dense/TF-IDF")
    min_score_threshold: float = Field(default=0.05, ge=0.0, le=1.0)


class EvalConfig(BaseModel):
    """Evaluation configuration."""
    min_cases: int = Field(default=20, ge=10)
    target_cases: int = Field(default=24, ge=20)
    max_optimizer_iterations: int = Field(default=3, ge=1, le=3)
    answerable_fact_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    correct_refusal_threshold: float = Field(default=0.90, ge=0.0, le=1.0)
    citation_validity_threshold: float = Field(default=0.95, ge=0.0, le=1.0)
    output_contract_threshold: float = Field(default=1.00, ge=0.0, le=1.0)


class BudgetConfig(BaseModel):
    """Token and latency budget configuration."""
    max_tokens: int = Field(default=500_000, ge=1000)
    max_minutes: float = Field(default=30.0, ge=0.5)
    min_roi_gain: float = Field(default=0.02, ge=0.0, le=1.0, description="Min pass-rate gain to justify next iter")


class SecurityConfig(BaseModel):
    """Security configuration."""
    max_file_size_mb: int = Field(default=50, ge=1)
    max_document_count: int = Field(default=100, ge=1)
    max_chunk_count: int = Field(default=10000, ge=100)
    http_domain_allowlist: list[str] = Field(
        default_factory=lambda: [
            "api.open-meteo.com",
            "geocoding-api.open-meteo.com",
            "worldtimeapi.org",
            "api.exchangerate-api.com",
        ]
    )


class ForgeAIConfig(BaseModel):
    """Master ForgeAI configuration."""
    llm: LLMConfig = Field(default_factory=LLMConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    evaluation: EvalConfig = Field(default_factory=EvalConfig)
    budget: BudgetConfig = Field(default_factory=BudgetConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    project_root: Path = Field(default_factory=Path.cwd)

    @classmethod
    def from_env(cls) -> "ForgeAIConfig":
        """Load configuration from environment variables (and local .env outside pytest)."""
        if not os.getenv("PYTEST_CURRENT_TEST"):
            load_dotenv(override=False)
        provider = os.getenv("FORGEAI_LLM_PROVIDER", "auto")
        api_key = os.getenv("FORGEAI_LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
        is_gemini = provider.lower() == "gemini" or (
            os.getenv("GEMINI_API_KEY") and not os.getenv("OPENAI_API_KEY")
        )
        default_base = (
            "https://generativelanguage.googleapis.com/v1beta/openai/"
            if is_gemini
            else "https://api.openai.com/v1"
        )
        default_model = "gemini-flash-lite-latest" if is_gemini else "gpt-4o-mini"
        fallbacks: list[dict[str, Any]] = []
        primary_proj = os.getenv("GEMINI_PRIMARY_PROJECT", "gcp_project_primary" if is_gemini else "default_project")
        gem_bk = os.getenv("GEMINI_BACKUP_KEY", "")
        if gem_bk and gem_bk != api_key and not gem_bk.startswith("your-"):
            fallbacks.append({
                "name": "gemini_backup",
                "provider": "gemini",
                "project_alias": os.getenv("GEMINI_BACKUP_PROJECT", "gcp_project_backup"),
                "weight": 2,
                "api_key": gem_bk,
                "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
                "model": os.getenv("FORGEAI_LLM_MODEL", "gemini-3.1-flash-lite-preview"),
                "judge_model": os.getenv("FORGEAI_JUDGE_MODEL", "gemini-3.1-flash-lite-preview"),
            })
        groq_bk = os.getenv("GROQ_BACKUP_KEY") or os.getenv("GROQ_API_KEY") or ""
        if groq_bk and groq_bk != api_key and not groq_bk.startswith("your-"):
            fallbacks.append({
                "name": "groq_backup",
                "provider": "groq",
                "project_alias": os.getenv("GROQ_ORG_ID", "groq_org_default"),
                "weight": 1,
                "api_key": groq_bk,
                "base_url": "https://api.groq.com/openai/v1",
                "model": os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
                "judge_model": os.getenv("GROQ_JUDGE_MODEL", "qwen/qwen3.8-27b"),
            })
        llm = LLMConfig(
            provider=provider,
            api_key=api_key,
            base_url=os.getenv("FORGEAI_LLM_BASE_URL", default_base),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("FORGEAI_LLM_MODEL", default_model),
            judge_model=os.getenv("FORGEAI_JUDGE_MODEL", os.getenv("FORGEAI_LLM_MODEL", default_model)),
            embedding_model=os.getenv("FORGEAI_EMBEDDING_MODEL"),
            is_thinking_model=os.getenv("FORGEAI_THINKING_MODEL", "false").lower() == "true",
            max_retries=int(os.getenv("FORGEAI_MAX_RETRIES", "3")),
            timeout=int(os.getenv("FORGEAI_TIMEOUT", "60")),
            max_tokens=int(os.getenv("FORGEAI_MAX_TOKENS", "4096")),
            primary_project_alias=primary_proj,
            fallback_endpoints=fallbacks,
        )
        budget = BudgetConfig(
            max_tokens=int(os.getenv("FORGEAI_BUDGET_MAX_TOKENS", "500000")),
            max_minutes=float(os.getenv("FORGEAI_BUDGET_MAX_MINUTES", "30.0")),
        )
        return cls(llm=llm, budget=budget)

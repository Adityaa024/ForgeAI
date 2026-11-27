"""Shared test fixtures for ForgeAI."""
import pytest
from pathlib import Path
import tempfile


@pytest.fixture
def tmp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def sample_brief(tmp_dir):
    brief = tmp_dir / "brief.txt"
    brief.write_text("I need an assistant that answers HR policy questions for store staff.")
    return brief


@pytest.fixture
def sample_docs_dir(tmp_dir):
    docs = tmp_dir / "docs"
    docs.mkdir()
    (docs / "policy.txt").write_text(
        "HR Policy Manual - Store Staff\n\n"
        "Section 1: Leave Policy\n"
        "All full-time employees are entitled to 20 days of annual leave per year.\n"
        "Leave must be approved by the department manager at least 2 weeks in advance.\n"
        "Unused leave cannot be carried over to the next year.\n\n"
        "Section 2: Dress Code\n"
        "All store staff must wear the company uniform during working hours.\n"
        "The uniform consists of a blue polo shirt and black trousers.\n"
        "Closed-toe shoes are mandatory for safety reasons.\n\n"
        "Section 3: Conduct\n"
        "Employees must treat customers with respect and professionalism.\n"
        "Any form of harassment will result in immediate disciplinary action.\n"
        "Smoking is only permitted in designated areas during break times.\n"
    )
    (docs / "staff.csv").write_text(
        "employee_id,name,department,role\n"
        "E001,Alice Smith,Sales,Store Manager\n"
        "E002,Bob Jones,Sales,Sales Associate\n"
        "E003,Carol White,Warehouse,Stock Controller\n"
    )
    return docs


@pytest.fixture
def mock_config():
    from forgeai.config import ForgeAIConfig, LLMConfig
    return ForgeAIConfig(
        llm=LLMConfig(provider="mock", api_key="test-key", model="mock-model", judge_model="mock-judge"),
    )


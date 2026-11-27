"""Unit tests for the tool registry and all tools."""
import pytest
from pathlib import Path
from forgeai.tools.registry import ToolRegistry, ToolSchema, build_default_registry
from forgeai.tools.calculator import safe_calculate, calculator_tool
from forgeai.tools.csv_lookup import csv_lookup_tool
from forgeai.tools.current_date import current_date_tool


class TestCalculator:
    def test_basic_addition(self):
        assert safe_calculate("2 + 3") == 5.0

    def test_multiplication(self):
        assert safe_calculate("4 * 5") == 20.0

    def test_division(self):
        assert safe_calculate("10 / 3") == pytest.approx(3.333, rel=0.01)

    def test_parentheses(self):
        assert safe_calculate("(2 + 3) * 4") == 20.0

    def test_power(self):
        assert safe_calculate("2 ** 10") == 1024.0

    def test_negative(self):
        assert safe_calculate("-5 + 3") == -2.0

    def test_sqrt(self):
        assert safe_calculate("sqrt(16)") == 4.0

    def test_pi(self):
        assert safe_calculate("pi") == pytest.approx(3.14159, rel=0.001)

    def test_rejects_eval_injection(self):
        with pytest.raises(ValueError):
            safe_calculate("__import__('os').system('echo hack')")

    def test_rejects_string(self):
        with pytest.raises(ValueError):
            safe_calculate("'hello'")

    def test_rejects_huge_exponent(self):
        with pytest.raises(ValueError):
            safe_calculate("2 ** 1000")

    def test_rejects_empty(self):
        with pytest.raises(ValueError):
            safe_calculate("")

    def test_tool_wrapper(self):
        result = calculator_tool("2 + 2")
        assert result["result"] == 4.0


class TestCSVLookup:
    @pytest.fixture
    def csv_file(self, tmp_path):
        f = tmp_path / "catalogue.csv"
        f.write_text("part_id,name,category,price\nP001,Fuel Filter,Filters,25.50\n"
                     "P002,Oil Filter,Filters,18.00\nP003,Spark Plug,Ignition,8.50\n"
                     "P004,Air Filter,Filters,22.00\nP005,Fuel Pump,Fuel System,120.00\n")
        return f

    def test_all_rows(self, csv_file):
        result = csv_lookup_tool(str(csv_file))
        assert result["total_matches"] == 5

    def test_filter_by_category(self, csv_file):
        result = csv_lookup_tool(str(csv_file), filters={"category": "Filters"})
        assert result["total_matches"] == 3

    def test_filter_by_name(self, csv_file):
        result = csv_lookup_tool(str(csv_file), filters={"name": "Fuel"})
        assert result["total_matches"] == 2

    def test_select_columns(self, csv_file):
        result = csv_lookup_tool(str(csv_file), columns=["part_id", "name"])
        assert "price" not in result["rows"][0]

    def test_max_rows(self, csv_file):
        result = csv_lookup_tool(str(csv_file), max_rows=2)
        assert len(result["rows"]) == 2 and result["total_matches"] == 5

    def test_no_match(self, csv_file):
        result = csv_lookup_tool(str(csv_file), filters={"name": "Nonexistent"})
        assert result["total_matches"] == 0

    def test_case_insensitive(self, csv_file):
        result = csv_lookup_tool(str(csv_file), filters={"name": "fuel"})
        assert result["total_matches"] == 2

    def test_missing_file(self):
        with pytest.raises(FileNotFoundError):
            csv_lookup_tool("/nonexistent/file.csv")


class TestCurrentDate:
    def test_returns_dict(self):
        result = current_date_tool()
        assert all(k in result for k in ["utc", "iso", "date", "time", "day_of_week"])

    def test_date_format(self):
        result = current_date_tool()
        assert len(result["date"]) == 10 and result["date"].count("-") == 2


class TestToolRegistry:
    def test_register_and_list(self):
        registry = ToolRegistry()
        schema = ToolSchema(tool_id="test", name="Test", description="Test", category="utility")
        registry.register(schema, lambda: {"ok": True})
        assert "test" in registry.list_tool_ids()

    def test_validate_ids(self):
        registry = ToolRegistry()
        schema = ToolSchema(tool_id="real", name="Real", description="Real", category="utility")
        registry.register(schema, lambda: None)
        valid, invalid = registry.validate_tool_ids(["real", "fake"])
        assert valid == ["real"] and invalid == ["fake"]

    def test_execute_unknown_tool(self):
        registry = ToolRegistry()
        result = registry.execute("nonexistent")
        assert not result.success

    def test_execute_tool(self):
        registry = ToolRegistry()
        schema = ToolSchema(tool_id="adder", name="Adder", description="Adds", category="computation")
        registry.register(schema, lambda a, b: a + b)
        result = registry.execute("adder", a=2, b=3)
        assert result.success and result.result == 5

    def test_default_registry(self):
        registry = build_default_registry()
        ids = registry.list_tool_ids()
        assert len(ids) == 4
        assert all(t in ids for t in ["csv_lookup", "calculator", "public_http_get", "current_date"])

    def test_hr_agent_should_not_get_weather(self):
        """CRITICAL: HR agent must NOT get irrelevant tools."""
        registry = build_default_registry()
        hr_reqs = "Answer HR policy questions about leave, dress code, and conduct for store staff"
        assert not registry.is_tool_relevant("public_http_get", hr_reqs)


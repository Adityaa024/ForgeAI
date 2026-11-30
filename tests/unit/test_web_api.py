"""API & Integration tests for the Foundry Workbench FastAPI backend."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from forgeai.web.server import app


class TestFoundryWorkbenchAPI:
    def test_health_tools_demos_runs(self):
        client = TestClient(app)

        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        tools = client.get("/api/tools")
        assert tools.status_code == 200
        assert len(tools.json()) == 4

        demos = client.get("/api/demos")
        assert demos.status_code == 200
        ids = [d["id"] for d in demos.json()]
        assert "hr_policy" in ids and "ship_spares" in ids

        runs = client.get("/api/runs")
        assert runs.status_code == 200
        assert len(runs.json()) >= 2

    def test_run_detail_chat_and_baseline(self):
        client = TestClient(app)
        detail = client.get("/api/runs/hr_policy_demo")
        assert detail.status_code == 200
        body = detail.json()
        assert body["final_report"]["total_cases"] == 24
        assert body["groundability"]["unsupported"] >= 2

        chat_resp = client.post("/api/chat", json={
            "run_id": "hr_policy_demo",
            "question": "How many days of annual leave do staff with 0-2 years tenure get?",
        })
        assert chat_resp.status_code == 200
        assert "20" in chat_resp.json()["answer"]

        # Test ship_spares real tool invocation via chat endpoint
        spares_chat = client.post("/api/chat", json={
            "run_id": "ship_spares_demo",
            "question": "Look up SP-1001 and calculate total cost for 10 units with 5% discount.",
        })
        assert spares_chat.status_code == 200
        s_json = spares_chat.json()
        assert "csv_lookup" in s_json["used_tools"]
        assert "calculator" in s_json["used_tools"]

        base = client.get("/api/baseline")
        assert base.status_code == 200
        assert "Factory vs. Human Baseline" in base.json()["markdown"]

    def test_upload_and_missing_run_errors(self):
        client = TestClient(app)
        up = client.post("/api/uploads", files=[("files", ("policy.txt", b"Annual bonus is 10%.", "text/plain"))])
        assert up.status_code == 200
        assert up.json()["upload_id"].startswith("upload_")

        assert client.get("/api/runs/does_not_exist_xyz").status_code == 404
        assert client.get("/api/runs/does_not_exist_xyz/status").status_code == 404

    def test_download_demo_files_and_guards(self):
        client = TestClient(app)
        ok_csv = client.get("/api/demos/ship_spares/files/parts_catalogue.csv")
        assert ok_csv.status_code == 200
        assert "part_id,part_name" in ok_csv.text

        ok_simple = client.get("/api/demos/unseen_it_sample/files/approved_hardware.csv")
        assert ok_simple.status_code == 200
        assert "HW-101" in ok_simple.text

        assert client.get("/api/demos/ship_spares/files/.hidden").status_code == 400
        assert client.get("/api/demos/ship_spares/files/nonexistent_999.csv").status_code == 404
        assert client.get("/api/demos/missing_preset/files/a.csv").status_code == 400


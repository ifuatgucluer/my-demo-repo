from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, _format: str, *_args: object) -> None:
        return


def run_script(path: str, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        ["bash", path, *args],
        cwd=REPO_ROOT,
        env=merged_env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_rollback_drill_simulates_failure_without_production_side_effects(tmp_path: Path) -> None:
    audit = tmp_path / "rollback-drill.log"
    result = run_script(
        "scripts/simulate_production_rollback.sh",
        "--fail-at",
        "health-check",
        "--audit-file",
        str(audit),
    )
    assert result.returncode == 0
    assert "DRY-RUN simulated failure at health-check" in result.stdout
    text = audit.read_text(encoding="utf-8")
    assert "step=stop-job" in text
    assert "step=health-check" in text
    assert "step=reenable-cron" not in text


def test_health_check_writes_prometheus_metrics_for_success(tmp_path: Path) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    metrics = tmp_path / "finance_automation.prom"
    try:
        result = run_script(
            "examples/monitoring/production_health_check.sh",
            f"http://127.0.0.1:{server.server_port}",
            env={"METRICS_FILE": str(metrics), "CURL_RETRY_COUNT": "0", "CURL_RETRY_DELAY": "0"},
        )
    finally:
        server.shutdown()
    assert result.returncode == 0
    metric_text = metrics.read_text(encoding="utf-8")
    assert "finance_automation_health_status 1" in metric_text
    assert "finance_automation_health_check_failures_total 0" in metric_text


def test_health_check_records_failure_without_webhook(tmp_path: Path) -> None:
    metrics = tmp_path / "finance_automation_failure.prom"
    result = run_script(
        "examples/monitoring/production_health_check.sh",
        "http://127.0.0.1:1",
        env={"METRICS_FILE": str(metrics), "CURL_RETRY_COUNT": "0", "CURL_RETRY_DELAY": "0"},
    )
    assert result.returncode == 1
    assert "ALERT_WEBHOOK_URL is not set" in result.stderr
    assert "finance_automation_health_status 0" in metrics.read_text(encoding="utf-8")


def test_release_workflow_monitoring_and_runbook_are_integrated() -> None:
    workflow = Path("examples/ci/finance-automation-release.yml").read_text(encoding="utf-8")
    runbook = Path("docs/runbooks/production-rollback.md").read_text(encoding="utf-8")
    prometheus = Path("examples/monitoring/prometheus.yml").read_text(encoding="utf-8")
    alerts = Path("examples/monitoring/finance-automation-alerts.yml").read_text(encoding="utf-8")
    dashboard = json.loads(Path("examples/monitoring/grafana-finance-automation-dashboard.json").read_text(encoding="utf-8"))

    assert "notify-failure" in workflow
    assert "ALERT_WEBHOOK_URL" in workflow
    assert "production_health_check.sh" in workflow
    assert "production" in workflow
    assert "simulate_production_rollback.sh" in runbook
    assert "node-exporter:9100" in prometheus
    assert "FinanceAutomationHealthCheckFailed" in alerts
    assert "finance_automation_health_status" in alerts
    assert dashboard["title"] == "Finance Automation Production Health"
    panel_titles = {panel["title"] for panel in dashboard["panels"]}
    assert {"Last health check", "Checks and failures", "Failure ratio (1h)"} <= panel_titles


def test_monitoring_simulator_emits_alert_states_and_presentation_script_exists(tmp_path: Path) -> None:
    output = tmp_path / "monitoring-simulation.json"
    result = subprocess.run(
        [
            PYTHON,
            "scripts/simulate_monitoring_alerts.py",
            "--status",
            "0",
            "--duration",
            "3.5",
            "--failures",
            "2",
            "--total",
            "4",
            "--output",
            str(output),
        ],
        cwd=REPO_ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    result_data = json.loads(output.read_text(encoding="utf-8"))
    assert json.loads(result.stdout)["alerts"] == result_data["alerts"]
    assert result_data["alerts"] == {
        "FinanceAutomationHealthCheckFailed": True,
        "FinanceAutomationHealthCheckSlow": True,
    }
    presentation = Path("docs/finance-automation-architecture-presentation.md").read_text(encoding="utf-8")
    assert "## Slayt 7 — Release pipeline" in presentation
    assert "## Slayt 9 — Rollback ve chaos dry-run" in presentation

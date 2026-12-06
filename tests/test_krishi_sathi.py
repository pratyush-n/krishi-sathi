"""
Comprehensive tests for Krishi-Sathi security fixes and bug fixes.
"""

import atexit
import csv
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

# Isolate SQLite DB before importing application modules so no stray DB is created in repo root.
_TEST_TMPDIR = tempfile.mkdtemp(prefix="krishi_sathi_test_")
_TEST_DB = os.path.join(_TEST_TMPDIR, "test_krishi_sathi.db")
os.environ["KRISHI_SATHI_DB_PATH"] = _TEST_DB
os.environ.pop("FLASK_DEBUG", None)
os.environ.pop("FLASK_HOST", None)
os.environ.pop("CORS_ORIGINS", None)
os.environ.pop("CDSE_ACCESS_TOKEN", None)
atexit.register(lambda: shutil.rmtree(_TEST_TMPDIR, ignore_errors=True))

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import config  # noqa: E402
import models  # noqa: E402
import nudge_engine  # noqa: E402
import pipeline  # noqa: E402
import app as app_module  # noqa: E402


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as test_client:
        yield test_client


# ═══════════════════════════════════════════════════════════════
#  Security Tests
# ═══════════════════════════════════════════════════════════════

def test_secure_server_defaults():
    assert config.DEBUG_MODE is False
    assert config.DEFAULT_HOST == "127.0.0.1"
    assert "*" not in config.CORS_ORIGINS
    assert "http://localhost:5000" in config.CORS_ORIGINS
    assert "http://127.0.0.1:5000" in config.CORS_ORIGINS


def test_cors_blocks_disallowed_origin(client):
    resp = client.get("/api/info", headers={"Origin": "https://evil.example"})
    assert resp.status_code == 200
    assert resp.headers.get("Access-Control-Allow-Origin") is None

    ok_resp = client.get("/api/info", headers={"Origin": "http://localhost:5000"})
    assert ok_resp.status_code == 200
    assert ok_resp.headers.get("Access-Control-Allow-Origin") == "http://localhost:5000"


def test_api_health_no_path_leak(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "healthy"
    assert "path" not in data["database"]
    raw = json.dumps(data)
    assert _TEST_TMPDIR not in raw
    assert REPO_ROOT not in raw


def test_api_model_info_relative_paths_only(client):
    resp = client.get("/api/model/info")
    assert resp.status_code == 200
    dep = resp.get_json()["deployment"]
    for key in ("artifact_path", "export_script_path", "manifest_path"):
        val = dep[key]
        assert not os.path.isabs(val), f"{key} must be relative, got {val}"
        assert not val.startswith("D:\\")
        assert val.startswith("artifacts/")


def test_pipeline_error_does_not_leak_traceback(client):
    with patch("pipeline.run_daily_pipeline", side_effect=RuntimeError("secret /internal/path failure")):
        resp = client.post("/api/pipeline/run/ludhiana")
    assert resp.status_code == 500
    data = resp.get_json()
    assert "traceback" not in data
    assert "/internal/path" not in json.dumps(data)


def test_token_requires_explicit_credentials_and_no_db_persistence(client, monkeypatch):
    monkeypatch.delenv("CDSE_ACCESS_TOKEN", raising=False)

    # Unauthenticated empty request must be rejected
    resp = client.post("/api/token", json={})
    assert resp.status_code == 400

    # Credentials endpoint never reports persisted DB passwords
    cred_resp = client.get("/api/credentials")
    assert cred_resp.status_code == 200
    assert cred_resp.get_json()["saved"] is False

    # Even if save=True is passed with valid login, credentials are NOT persisted
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"access_token": "tok_123", "expires_in": 600, "refresh_token": "ref_1"}
    mock_resp.raise_for_status.return_value = None

    with patch.object(app_module.http_requests, "post", return_value=mock_resp):
        login_resp = client.post(
            "/api/token",
            json={"username": "user@example.com", "password": "secret", "save": True},
        )
    assert login_resp.status_code == 200
    assert login_resp.get_json()["access_token"] == "tok_123"

    # Subsequent empty request still rejected (no stored credentials)
    resp_after = client.post("/api/token", json={})
    assert resp_after.status_code == 400

    # No credentials table storing plaintext/base64 passwords
    conn = pipeline.get_db()
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    conn.close()
    assert "credentials" not in tables

    # Env var CDSE_ACCESS_TOKEN works when explicitly configured
    monkeypatch.setenv("CDSE_ACCESS_TOKEN", "env_tok_456")
    env_resp = client.post("/api/token", json={})
    assert env_resp.status_code == 200
    assert env_resp.get_json()["access_token"] == "env_tok_456"


def test_manifest_uses_relative_paths():
    manifest_file = os.path.join(REPO_ROOT, "artifacts", "model_export_manifest.json")
    with open(manifest_file, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    assert manifest["artifact_path"] == "artifacts/krishi_sathi_smc_v2.onnx"
    assert manifest["export_script_path"] == "artifacts/export_smc_to_onnx.py"


# ═══════════════════════════════════════════════════════════════
#  Logic & Runtime Bug Tests
# ═══════════════════════════════════════════════════════════════

@pytest.mark.parametrize("month", [11, 12, 1, 2])
def test_winter_advisory_months(client, month):
    class FixedDateTime(datetime):
        @classmethod
        def utcnow(cls):
            return cls(2026, month, 15, 12, 0, 0)

    with patch.object(app_module, "datetime", FixedDateTime):
        resp = client.get("/api/advisory/ludhiana")
    assert resp.status_code == 200
    advisories = resp.get_json()["advisories"]
    assert advisories
    for adv in advisories:
        assert any("Winter: protect crops from frost" in tip for tip in adv["tips"]), (
            f"Expected winter frost tip for month={month}, got {adv['tips']}"
        )


def test_critical_pest_severity_and_template_no_leading_space():
    engine = nudge_engine.PestAlertEngine()
    crit_alert = engine.generate_alert(
        "LDH-F01", "Wheat Field Alpha", {"zone": "east_section", "severity": "critical"}
    )
    high_alert = engine.generate_alert(
        "LDH-F01", "Wheat Field Alpha", {"zone": "east_section", "severity": "high"}
    )
    med_alert = engine.generate_alert(
        "LDH-F01", "Wheat Field Alpha", {"zone": "east_section", "severity": "medium"}
    )
    low_alert = engine.generate_alert(
        "LDH-F01", "Wheat Field Alpha", {"zone": "east_section", "severity": "low"}
    )

    assert crit_alert["urgency"] == "critical"
    assert high_alert["urgency"] == "critical"
    assert med_alert["urgency"] == "medium"
    assert low_alert["urgency"] == "low"
    assert not crit_alert["message_en"].startswith(" ")
    assert not config.NUDGE_TEMPLATES["pest_alert"]["en"].startswith(" ")
    assert not config.NUDGE_TEMPLATES["pest_alert"]["hi"].startswith(" ")


def test_irrigation_type_resolved_from_sqlite_row():
    sqlite_field = {"crop": "wheat", "irrigation_type": "canal"}
    config_field = {"crop": "wheat", "irrigation": "drip"}
    missing_field = {"crop": "wheat"}

    site = config.PILOT_SITES["ludhiana"]
    latest = {"ndvi": 0.5, "ndwi": 0.1}

    assert app_module._build_smc_kwargs(latest, [], site, sqlite_field, 40)["irrigation_type"] == "canal"
    assert app_module._build_smc_kwargs(latest, [], site, config_field, 40)["irrigation_type"] == "drip"
    assert app_module._build_smc_kwargs(latest, [], site, missing_field, 40)["irrigation_type"] == "rainfed"


def test_weather_7d_slicing_prevents_inflation():
    # 30 days of weather with 10mm rainfall and 5mm ET0 per day
    weather_30d = [
        {"date": f"2026-01-{i + 1:02d}", "rainfall_mm": 10.0, "et0": 5.0, "temp_max": 30.0, "temp_min": 18.0, "humidity": 60.0, "wind_speed": 8.0}
        for i in range(30)
    ]
    site = config.PILOT_SITES["ludhiana"]
    field = site["fields"][0]
    kwargs = app_module._build_smc_kwargs({"ndvi": 0.5, "ndwi": 0.0}, weather_30d, site, field, 50)
    assert kwargs["rainfall_7d"] == pytest.approx(70.0)
    assert kwargs["et0_7d"] == pytest.approx(35.0)


def test_zero_ndvi_and_ndwi_preserved(client):
    today = datetime.utcnow().strftime("%Y-%m-%d")
    field_id = "ICR-F01"
    # Clear existing indices for ICR-F01 and insert explicit 0.0 values
    conn = pipeline.get_db()
    conn.execute("DELETE FROM spectral_indices WHERE field_id = ?", (field_id,))
    conn.execute(
        """
        INSERT INTO spectral_indices
        (field_id, date, ndvi, ndwi, evi, savi, msavi, ndre, gndvi, lswi, nbr, reci, bsi, cig, ndmi, cloud_cover, source_scene)
        VALUES (?, ?, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 5.0, 'test_zero')
        """,
        (field_id, today),
    )
    conn.commit()
    conn.close()

    # Dashboard must classify 0.0 rather than "unknown"
    dash_resp = client.get("/api/dashboard/icrisat")
    assert dash_resp.status_code == 200
    fields = {f["field_id"]: f for f in dash_resp.get_json()["fields"]}
    assert fields[field_id]["latest_ndvi"] == 0.0
    assert fields[field_id]["latest_ndwi"] == 0.0
    assert fields[field_id]["ndvi_class"] == "barren"
    assert fields[field_id]["ndwi_class"] == "moderate"

    # CSV export must output 0.0 rather than blank strings
    csv_resp = client.get("/api/export/icrisat")
    assert csv_resp.status_code == 200
    rows = list(csv.DictReader(io.StringIO(csv_resp.get_data(as_text=True))))
    icr_row = next(r for r in rows if r["Field ID"] == field_id)
    assert icr_row["Latest NDVI"] == "0.0"
    assert icr_row["Latest NDWI"] == "0.0"


def test_rainfed_nudge_conservation_message():
    engine = nudge_engine.IrrigationNudgeEngine()

    # Critical stress on rainfed field (critical threshold = 12)
    crit = engine.generate_nudge(
        field_id="ICR-F01",
        field_name="Dryland Block 1",
        smc_percent=10.0,
        crop="sorghum",
        sowing_date="2026-06-15",
        irrigation_type="rainfed",
        area_ha=5.0,
    )
    assert crit["nudge_type"] == "rainfed_conservation"
    assert crit["urgency"] == "critical"
    assert crit["duration_minutes"] == 0
    assert "0 mins rainfed" not in crit["message_en"]
    assert "rainfed" in crit["message_en"].lower()

    # Medium stress on rainfed field (between critical=12 and adjusted_trigger)
    med = engine.generate_nudge(
        field_id="ICR-F01",
        field_name="Dryland Block 1",
        smc_percent=15.0,
        crop="sorghum",
        sowing_date="2026-06-15",
        irrigation_type="rainfed",
        area_ha=5.0,
        rainfall_forecast_mm=0.0,
    )
    assert med["nudge_type"] == "rainfed_conservation"
    assert med["urgency"] == "medium"
    assert med["duration_minutes"] == 0
    assert "0 mins rainfed" not in med["message_en"]


def test_pipeline_short_weather_arrays_no_index_error():
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "daily": {
            "time": ["2026-01-01", "2026-01-02", "2026-01-03"],
            "temperature_2m_max": [28.0],  # shorter than time
            "temperature_2m_min": [14.0, 15.0],
            # relative_humidity_2m_mean missing completely
            "precipitation_sum": [0.0, 2.5, 1.0],
            "windspeed_10m_max": [],
            "et0_fao_evapotranspiration": [4.1],
        }
    }

    with patch.object(pipeline.http_requests, "get", return_value=mock_resp):
        records = pipeline.fetch_weather(30.9, 75.85, "ludhiana", days_past=3)

    assert len(records) == 3
    assert records[0]["temp_max"] == 28.0
    assert records[2]["temp_max"] is None
    assert records[1]["humidity"] is None
    assert records[1]["rainfall_mm"] == 2.5
    assert records[2]["et0"] is None


def test_pipeline_no_db_side_effect_on_import(tmp_path):
    db_file = tmp_path / "should_not_exist.db"
    env = os.environ.copy()
    env["KRISHI_SATHI_DB_PATH"] = str(db_file)
    proc = subprocess.run(
        [sys.executable, "-c", "import pipeline"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.returncode == 0
    assert not db_file.exists(), "Importing pipeline must not create SQLite DB file"


def test_pipeline_anomalies_unique_constraint():
    conn = pipeline.get_db()
    conn.execute("DELETE FROM anomalies WHERE field_id = 'TEST-UNIQ'")
    for _ in range(3):
        conn.execute(
            """
            INSERT OR IGNORE INTO anomalies
            (field_id, date, anomaly_type, severity, zone, ndvi_drop, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ("TEST-UNIQ", "2026-03-01", "pest_damage", "high", "east_section", 0.15, "test"),
        )
    conn.commit()
    count = conn.execute(
        "SELECT COUNT(*) FROM anomalies WHERE field_id = 'TEST-UNIQ'"
    ).fetchone()[0]
    conn.close()
    assert count == 1


def test_pipeline_ndwi_vs_lswi_formulas():
    # McFeeters NDWI = (Green - NIR) / (Green + NIR)
    assert pipeline.compute_ndwi(green=0.2, nir=0.6) == pytest.approx(-0.5)
    # LSWI = (NIR - SWIR1) / (NIR + SWIR1)
    assert pipeline.compute_lswi(nir=0.6, swir1=0.2) == pytest.approx(0.5)


def test_batch_predict_ignores_self_key():
    preds = models.smc_model.batch_predict([
        {"field_id": "F1", "self": "malicious_override", "ndvi": 0.55, "ndwi": 0.1}
    ])
    assert len(preds) == 1
    assert preds[0]["field_id"] == "F1"
    assert "smc_percent" in preds[0]


def test_alert_digest_sorting_counts_and_lookback_label(client):
    field_id = "LDH-F01"
    today = datetime.utcnow()
    # Insert 5 observations spaced 5 days apart (20-day span) with a clear NDVI decline
    conn = pipeline.get_db()
    conn.execute("DELETE FROM spectral_indices WHERE field_id = ?", (field_id,))
    ndvi_vals = [0.75, 0.72, 0.68, 0.64, 0.58]
    for idx, val in enumerate(ndvi_vals):
        d = (today - timedelta(days=(len(ndvi_vals) - 1 - idx) * 5)).strftime("%Y-%m-%d")
        conn.execute(
            """
            INSERT INTO spectral_indices
            (field_id, date, ndvi, ndwi, evi, savi, msavi, ndre, gndvi, lswi, nbr, reci, bsi, cig, ndmi, cloud_cover, source_scene)
            VALUES (?, ?, ?, 0.05, 0.5, 0.45, 0.45, 0.3, 0.5, 0.05, 0.3, 2.0, 0.1, 1.5, 0.05, 5.0, 'test_digest')
            """,
            (field_id, d, val),
        )
    conn.commit()
    conn.close()

    fake_anomalies = [
        {"date": today.strftime("%Y-%m-%d"), "type": "pest_damage", "severity": "high", "ndvi_drop": 0.12, "description": "High pest"},
        {"date": today.strftime("%Y-%m-%d"), "type": "growth_lag", "severity": "medium", "ndvi_drop": 0.08, "description": "Med lag"},
    ]
    with patch.object(app_module.pest_detector, "detect_anomalies", return_value=fake_anomalies):
        resp = client.get("/api/alerts/digest/ludhiana")

    assert resp.status_code == 200
    data = resp.get_json()
    ndvi_alerts = [a for a in data["alerts"] if a["type"] == "ndvi_decline" and a["field_id"] == field_id]
    assert ndvi_alerts
    assert "over 20 days" in ndvi_alerts[0]["message"]
    assert "in 7 days" not in ndvi_alerts[0]["message"]

    # High and medium severities must be counted in warnings and sorted before low/info
    assert data["warnings"] >= 2
    severities = [a["severity"] for a in data["alerts"]]
    rank = {"critical": 0, "high": 1, "warning": 2, "medium": 3, "low": 4, "info": 5}
    ranks = [rank[s] for s in severities]
    assert ranks == sorted(ranks)

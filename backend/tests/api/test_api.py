import pytest


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "X-Process-Time-Ms" in response.headers


def test_simulation_reproduces_case_study(client, case_payload):
    response = client.post("/api/v1/simulations", json=case_payload)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["connection_type_label"] == "Bifásica a três condutores"
    assert body["consumption"]["billable_consumption_kwh"] == pytest.approx(215.83, abs=0.01)
    assert body["array"]["module_count"] == 4
    assert body["array"]["installed_power_kwp"] == pytest.approx(2.34)
    assert body["inverter"]["inverter"]["id"] == "ref-inv-2k0"
    assert body["financial"]["investment_brl"] == pytest.approx(10764)
    assert round(body["financial"]["simple_payback_years"], 1) == 4.0
    assert body["irradiance"]["source"] == "nasa_power"
    assert body["premises"]["performance_ratio"] == 0.78
    assert body["premises"]["installation_year"] == 2026
    assert len(body["memorial"]) >= 15
    assert body["memorial"][1]["substitution"] == "265,83 − 50"
    assert body["elapsed_ms"] < 3000  # RNF01


def test_simulation_is_deterministic(client, case_payload):
    first = client.post("/api/v1/simulations", json=case_payload).json()
    second = client.post("/api/v1/simulations", json=case_payload).json()
    first.pop("elapsed_ms"), second.pop("elapsed_ms")
    first["irradiance"].pop("from_cache"), second["irradiance"].pop("from_cache")
    assert first == second


def test_installation_year_defaults_to_current_year(client, case_payload, today_year):
    case_payload["premises"] = {}
    body = client.post("/api/v1/simulations", json=case_payload).json()
    assert body["premises"]["installation_year"] == today_year
    assert body["premises"]["apply_fio_b"] is True
    assert any(step["code"] == "fio_b_charge" for step in body["memorial"])


def test_tariff_override_is_used(client, case_payload):
    case_payload["tariff_override"] = {"energy_tariff_brl_kwh": 0.5, "tusd_fio_b_brl_kwh": 0.1}
    body = client.post("/api/v1/simulations", json=case_payload).json()
    assert body["tariff"]["id"] == "user_provided"
    assert body["financial"]["first_year_gross_savings_brl"] == pytest.approx(2590 * 0.5, abs=1)


def test_validation_errors_return_422(client, case_payload):
    case_payload["monthly_consumption_kwh"] = [-1] * 12
    assert client.post("/api/v1/simulations", json=case_payload).status_code == 422

    case_payload["monthly_consumption_kwh"] = []
    assert client.post("/api/v1/simulations", json=case_payload).status_code == 422

    case_payload["monthly_consumption_kwh"] = [100] * 12
    case_payload["location"] = {"latitude": 95, "longitude": 0}
    assert client.post("/api/v1/simulations", json=case_payload).status_code == 422


def test_domain_errors_are_reported_in_portuguese(client, case_payload):
    case_payload["monthly_consumption_kwh"] = [50] * 12
    response = client.post("/api/v1/simulations", json=case_payload)
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "insufficient_consumption_data"
    assert "custo de disponibilidade" in body["detail"]


def test_unknown_module_is_rejected(client, case_payload):
    case_payload["module_id"] = "nao-existe"
    response = client.post("/api/v1/simulations", json=case_payload)
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_input"


def test_catalog_endpoints(client):
    modules = client.get("/api/v1/catalog/modules").json()
    inverters = client.get("/api/v1/catalog/inverters").json()
    tariffs = client.get("/api/v1/catalog/tariffs").json()
    types = client.get("/api/v1/catalog/connection-types").json()

    assert any(m["id"] == "ref-mono-585" for m in modules)
    assert inverters[0]["nominal_ac_power_w"] <= inverters[-1]["nominal_ac_power_w"]
    assert any(t["id"] == "copel-b1-2026" for t in tariffs)
    assert {t["value"]: t["availability_cost_kwh"] for t in types}["three_phase"] == 100


def test_irradiance_endpoint_uses_cache_on_second_call(client, fake_provider):
    first = client.get("/api/v1/irradiance", params={"latitude": -25.52, "longitude": -48.51})
    second = client.get("/api/v1/irradiance", params={"latitude": -25.52, "longitude": -48.51})
    assert first.status_code == 200
    assert first.json()["from_cache"] is False
    assert second.json()["from_cache"] is True
    assert fake_provider.calls == 1


def test_irradiance_fallback_when_provider_fails(client, fake_provider):
    fake_provider.fail = True
    body = client.get("/api/v1/irradiance", params={"latitude": -25.52, "longitude": -48.51}).json()
    assert body["source"] == "local_atlas"
    assert body["is_approximate"] is True


def test_report_endpoint_returns_pdf(client, case_payload):
    pytest.importorskip("weasyprint")
    response = client.post("/api/v1/simulations/report", json=case_payload)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert response.content[:5] == b"%PDF-"

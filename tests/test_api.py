"""API tests for the fake HL7 server."""

from __future__ import annotations

from fastapi.testclient import TestClient

from fake_hl7.app import app

client = TestClient(app)


def test_health() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_index_served() -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "Fake HL7 Server" in res.text


def test_static_assets() -> None:
    css = client.get("/static/app.css")
    js = client.get("/static/app.js")
    assert css.status_code == 200
    assert js.status_code == 200
    assert "Polling" in js.text or "POLL_MS" in js.text


def test_adt_a01_profile() -> None:
    res = client.get("/api/records", params={"profile": "adt-a01", "seed": 1})
    assert res.status_code == 200
    body = res.json()
    assert body["profile"] == "adt-a01"
    assert body["event"] == "A01"
    assert "MSH|" in body["hl7"]
    assert "2.9.1" in body["hl7"]
    assert "ADT^A01" in body["hl7"]
    segment_names = [s["name"] for s in body["segments"]]
    for name in ["MSH", "EVN", "PID", "PD1", "NK1", "PV1", "PV2", "AL1", "DG1", "GT1", "IN1", "OBX"]:
        assert name in segment_names
    assert body["fhir"]["resourceType"] == "Bundle"
    types = {e["resource"]["resourceType"] for e in body["fhir"]["entry"]}
    assert "Patient" in types
    assert "Encounter" in types
    assert "Coverage" in types
    assert "AllergyIntolerance" in types
    assert "Condition" in types


def test_adt_set_a03_has_discharge() -> None:
    res = client.get(
        "/api/records",
        params={"profile": "adt-set", "event": "A03", "seed": 2},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["event"] == "A03"
    assert "ADT^A03" in body["hl7"]
    pv1 = next(s for s in body["segments"] if s["name"] == "PV1")
    # PV1-45 Discharge Date/Time and PV1-36 Discharge Disposition
    fields = {f["index"]: f for f in pv1["fields"]}
    assert fields[45]["value"]  # discharge datetime populated
    assert fields[36]["value"]  # disposition populated


def test_adt_set_a08() -> None:
    res = client.get(
        "/api/records",
        params={"profile": "adt-set", "event": "A08", "seed": 3},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["event"] == "A08"
    assert "ADT^A08" in body["hl7"]


def test_oru_r01_panel() -> None:
    res = client.get("/api/records", params={"profile": "oru-r01", "seed": 4})
    assert res.status_code == 200
    body = res.json()
    assert body["event"] == "R01"
    assert "ORU^R01" in body["hl7"]
    segment_names = [s["name"] for s in body["segments"]]
    assert segment_names.count("OBX") >= 5
    assert "OBR" in segment_names
    types = {e["resource"]["resourceType"] for e in body["fhir"]["entry"]}
    assert "DiagnosticReport" in types
    assert "Observation" in types


def test_fhir_profile() -> None:
    res = client.get("/api/records", params={"profile": "fhir", "seed": 5})
    assert res.status_code == 200
    body = res.json()
    assert body["profile"] == "fhir"
    types = {e["resource"]["resourceType"] for e in body["fhir"]["entry"]}
    assert types >= {"Patient", "Encounter", "Observation", "Coverage"}
    assert "MSH|" in body["hl7"]
    assert "ADT^A01" in body["hl7"]


def test_shared_mrn_across_v2_and_fhir() -> None:
    res = client.get("/api/records", params={"profile": "adt-a01", "seed": 99})
    assert res.status_code == 200
    body = res.json()
    mrn = body["mrn"]
    assert mrn
    assert mrn in body["hl7"]
    patient = next(
        e["resource"]
        for e in body["fhir"]["entry"]
        if e["resource"]["resourceType"] == "Patient"
    )
    identifiers = [i["value"] for i in patient["identifier"]]
    assert mrn in identifiers


def test_deterministic_seed() -> None:
    a = client.get("/api/records", params={"profile": "adt-a01", "seed": 42}).json()
    b = client.get("/api/records", params={"profile": "adt-a01", "seed": 42}).json()
    assert a["mrn"] == b["mrn"]
    assert a["patientName"] == b["patientName"]


def test_pid_fields_labeled() -> None:
    res = client.get("/api/records", params={"profile": "adt-a01", "seed": 7})
    body = res.json()
    pid = next(s for s in body["segments"] if s["name"] == "PID")
    names = {f["index"]: f["name"] for f in pid["fields"]}
    assert names[5] == "Patient Name"
    assert names[3] == "Patient Identifier List"
    assert any(f["value"] for f in pid["fields"] if f["index"] == 5)

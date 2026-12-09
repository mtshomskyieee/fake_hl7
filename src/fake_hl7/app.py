"""FastAPI fake HL7 server: generate records and serve the viewer."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from fake_hl7.facts import build_case, case_summary
from fake_hl7.fhir.bundle import build_fhir_bundle, fhir_summary_fields
from fake_hl7.v2.render import render_v2

Profile = Literal["adt-a01", "adt-set", "oru-r01", "fhir"]
AdtEvent = Literal["A01", "A03", "A08"]

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Fake HL7 Server",
    description="Generate realistic fake HL7 v2.9.1 messages and FHIR R5 bundles.",
    version="0.1.0",
)


def _resolve_event(profile: Profile, event: AdtEvent | None) -> str:
    if profile == "oru-r01":
        return "R01"
    if profile == "fhir":
        return "A01"
    if profile == "adt-a01":
        return "A01"
    return event or "A01"


def generate_record(
    profile: Profile,
    event: AdtEvent | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    resolved_event = _resolve_event(profile, event)
    case = build_case(seed=seed, event=resolved_event)
    er7, segments = render_v2(case, profile, resolved_event)
    fhir = build_fhir_bundle(case, profile, resolved_event)

    # Enrich FHIR entries with summary fields for the UI.
    fhir_entries = []
    for entry in fhir.get("entry", []):
        resource = entry.get("resource", {})
        fhir_entries.append(
            {
                "resourceType": resource.get("resourceType"),
                "id": resource.get("id"),
                "summary": fhir_summary_fields(resource),
                "resource": resource,
            }
        )

    return {
        "id": str(uuid4()),
        "profile": profile,
        "event": resolved_event,
        "createdAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": case_summary(case, resolved_event),
        "mrn": case.mrn,
        "patientName": case.display_name(),
        "hl7": er7.replace("\r", "\n"),
        "hl7Raw": er7,
        "segments": segments,
        "fhir": fhir,
        "fhirEntries": fhir_entries,
    }


@app.get("/api/records")
def get_record(
    profile: Profile = Query(
        default="adt-a01",
        description="Message profile: adt-a01, adt-set, oru-r01, or fhir",
    ),
    event: AdtEvent | None = Query(
        default=None,
        description="ADT event for adt-set: A01, A03, or A08",
    ),
    seed: int | None = Query(
        default=None,
        description="Optional Faker seed for deterministic output",
    ),
) -> dict[str, Any]:
    if profile == "adt-set" and event is not None and event not in ("A01", "A03", "A08"):
        raise HTTPException(status_code=400, detail="event must be A01, A03, or A08")
    return generate_record(profile=profile, event=event, seed=seed)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def main() -> None:
    import uvicorn

    uvicorn.run("fake_hl7.app:app", host="127.0.0.1", port=8000, reload=True)

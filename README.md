# Fake HL7 Server

Local sandbox for **interface engineers, EHR analysts, and FHIR developers**. Generate realistic **HL7 v2.9.1** (ER7) messages and matching **FHIR R5** bundles without a live HIS/LIS. Use it to exercise parsers, queues, and UI work against known-good fake traffic.

![Fake HL7 Server viewer — accumulated ADT/ORU records with MSH field review](docs/fake-hl7-viewer.png)

Each API response is one coherent clinical case: the same MRN, name, encounter, and labs appear in both the v2 pipe-delimited message and the FHIR Bundle.

---

## Prerequisites

- Python **3.12+**
- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)

---

## Start the server

From the repo root:

```bash
uv sync
uv run uvicorn fake_hl7.app:app --reload
```

Equivalent entrypoint:

```bash
uv run fake-hl7
```

### Default host and port

| Surface | URL |
|---------|-----|
| Viewer (Start / Stop polling UI) | http://127.0.0.1:8000/ |
| Generate one record | http://127.0.0.1:8000/api/records |
| Health check | http://127.0.0.1:8000/api/health |
| OpenAPI (Swagger) | http://127.0.0.1:8000/docs |
| Static assets | http://127.0.0.1:8000/static/… |

Defaults: **host `127.0.0.1`**, **port `8000`**.

Change them with uvicorn flags:

```bash
uv run uvicorn fake_hl7.app:app --host 0.0.0.0 --port 8080
```

Then open `http://<host>:8080/`.

---

## Using the viewer

1. Open http://127.0.0.1:8000/
2. Pick a **Profile** (`ADT^A01`, ADT set, `ORU^R01`, or FHIR focus)
3. Press **Start** — the page requests a new record immediately, then every **10 seconds**, and appends to the left list
4. Press **Stop** — polling ends; click a row to pretty-print segments and FHIR resources on the right

Profile/event stay locked while polling is running.

---

## Message profiles

| `profile` | Clinical shape |
|-----------|----------------|
| `adt-a01` | Full ADT^A01 admit — MSH, EVN, PID, PD1, NK1, PV1, PV2, AL1, DG1, GT1, IN1, OBX |
| `adt-set` | Same segment depth; pass `event=A01` (admit), `A03` (discharge), or `A08` (update) |
| `oru-r01` | ORU^R01 lab result — MSH, PID, PV1, OBR, multi-row chemistry OBX |
| `fhir` | FHIR R5 Bundle (Patient, Encounter, Observation, Coverage) plus a compact ADT^A01 |

Standards pinned in code: **HL7 v2.9.1** (`MSH-12`), **FHIR R5** (`5.0.0`).

---

## Making a request

### Browser / curl

```bash
# Full admit
curl -s 'http://127.0.0.1:8000/api/records?profile=adt-a01' | jq .

# Discharge
curl -s 'http://127.0.0.1:8000/api/records?profile=adt-set&event=A03' | jq .

# Lab result
curl -s 'http://127.0.0.1:8000/api/records?profile=oru-r01' | jq .

# Deterministic patient (same MRN/name every time)
curl -s 'http://127.0.0.1:8000/api/records?profile=adt-a01&seed=42' | jq .
```

### Query parameters

| Param | Required | Description |
|-------|----------|-------------|
| `profile` | no (default `adt-a01`) | `adt-a01` \| `adt-set` \| `oru-r01` \| `fhir` |
| `event` | for `adt-set` | `A01` \| `A03` \| `A08` |
| `seed` | no | Integer Faker seed for repeatable fixtures |

### Response shape (what to attach to)

Wire the JSON into your client, queue, or test harness. Important fields:

| Field | Use |
|-------|-----|
| `hl7` | Human-readable ER7 (`\n` separators) — good for logs and the viewer |
| `hl7Raw` | Wire-style ER7 with `\r` segment terminators — feed this to an HL7 parser / MLLP simulator |
| `segments` | Labeled field tree (`index`, `name`, `value`, `components`) — assert PID-5, PV1-44, etc. without re-parsing |
| `fhir` | Full FHIR R5 `Bundle` (`type: collection`) |
| `fhirEntries` | Same resources with a short `summary` map for UIs |
| `mrn` / `patientName` / `summary` | Quick keys for correlation across v2 and FHIR |
| `id` / `createdAt` / `profile` / `event` | Provenance for accumulated streams |

Example attachment (Python):

```python
import httpx

r = httpx.get(
    "http://127.0.0.1:8000/api/records",
    params={"profile": "oru-r01"},
)
record = r.json()

# Feed an HL7 v2 consumer
raw_er7 = record["hl7Raw"]          # \r-delimited

# Feed a FHIR client
bundle = record["fhir"]             # resourceType == Bundle

# Assert without a full parser
pid = next(s for s in record["segments"] if s["name"] == "PID")
patient_name = next(f["value"] for f in pid["fields"] if f["index"] == 5)
assert record["mrn"] in record["hl7"]
```

Example attachment (JavaScript / fetch):

```js
const res = await fetch("http://127.0.0.1:8000/api/records?profile=adt-a01");
const record = await res.json();

// Same-origin viewer does this every 10s while Start is active
console.log(record.summary, record.hl7Raw, record.fhir.entry.length);
```

Health probe for orchestration:

```bash
curl -sf http://127.0.0.1:8000/api/health
# {"status":"ok"}
```

---

## How to modify generated fields

Generation is layered. Change the layer that matches what you need.

```
Request → ClinicalCase (facts) → v2 ER7 + FHIR Bundle
              ↑
         Faker + Hl7Provider
```

### 1. Coded vocabularies (sex, patient class, ICD-10, labs, …)

Edit lists at the top of [`src/fake_hl7/faker_ext.py`](src/fake_hl7/faker_ext.py), for example:

- `SEX`, `PATIENT_CLASS`, `ADMIT_SOURCE`, `DISCHARGE_DISPOSITION`
- `DIAGNOSES` (ICD-10-CM style)
- `ALLERGENS`, `LAB_PANEL` (LOINC + reference ranges)
- `FACILITY_NAMES`, `SENDING_APPS`

`Hl7Provider` methods (`hl7_mrn`, `hl7_sex`, `hl7_lab_panel`, …) pick from those lists.

### 2. Patient / visit fact assembly

[`src/fake_hl7/facts.py`](src/fake_hl7/facts.py) — `build_case()` builds one `ClinicalCase` (MRN, demographics, NK1, PV1 location, insurance, observations). Adjust defaults there (e.g. always inpatient, fixed facility, custom SSN format).

### 3. Which HL7 fields are emitted and their labels

[`src/fake_hl7/v2/catalog.py`](src/fake_hl7/v2/catalog.py) — segment field catalogs and `PROFILE_SEGMENTS` (which segments each profile includes).

[`src/fake_hl7/v2/render.py`](src/fake_hl7/v2/render.py) — maps `ClinicalCase` → MSH/PID/PV1/… field values. Change a mapping (e.g. PID-3 assigning authority, PV1 hospital service) here.

### 4. FHIR resource shape

[`src/fake_hl7/fhir/bundle.py`](src/fake_hl7/fhir/bundle.py) — Patient, Encounter, Observation, Coverage, AllergyIntolerance, Condition, RelatedPerson, DiagnosticReport. Profile logic in `build_fhir_bundle()` controls which resources appear.

### 5. API surface / new query params

[`src/fake_hl7/app.py`](src/fake_hl7/app.py) — `GET /api/records` and the JSON envelope. After edits with `--reload`, uvicorn reloads automatically.

**Tip:** use `?seed=<int>` while iterating so the same synthetic patient comes back until you change the generators.

---

## Tests

```bash
uv run pytest
```

Covers each profile, A03 discharge fields, shared MRN across v2/FHIR, and that the viewer HTML is served.

---

## Project layout

```
src/fake_hl7/
  app.py              FastAPI routes + static mount
  facts.py            Shared ClinicalCase
  faker_ext.py        Hl7Provider (MRN, codes, timestamps, lab panel)
  v2/catalog.py       Segment field catalogs
  v2/render.py        ER7 + labeled field tree
  fhir/bundle.py      FHIR R5 Bundle builder
  static/             Viewer (HTML / CSS / JS)
docs/
  fake-hl7-viewer.png Product screenshot
```

---

## Notes for clinical environments

- Output is **synthetic**. Do not treat MRNs, NPIs, or SSNs as real identifiers.
- Default bind is **loopback only** (`127.0.0.1`). Use `--host 0.0.0.0` only on trusted networks.
- This is a **generator**, not an MLLP listener. Point your engine at `hl7Raw` / `fhir` over HTTP, or wrap the response in your existing channel adapter.

---

## License

MIT — see [LICENSE](LICENSE).

"""Build a FHIR R5 Bundle from a ClinicalCase."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from fake_hl7.facts import ClinicalCase, ObservationFact

FHIR_VERSION = "5.0.0"


def _iso(when: datetime | None) -> str | None:
    if when is None:
        return None
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def _date_only(when: datetime | None) -> str | None:
    if when is None:
        return None
    return when.strftime("%Y-%m-%d")


def _human_name(name: Any) -> dict[str, Any]:
    result: dict[str, Any] = {
        "use": "official",
        "family": name.family,
        "given": [g for g in [name.given, name.middle] if g],
    }
    if name.prefix:
        result["prefix"] = [name.prefix]
    if name.suffix:
        result["suffix"] = [name.suffix]
    return result


def _address(addr: Any) -> dict[str, Any]:
    return {
        "use": "home",
        "line": [addr.street],
        "city": addr.city,
        "state": addr.state,
        "postalCode": addr.zip,
        "country": addr.country,
    }


def _telecom_phone(phone: Any) -> dict[str, Any]:
    return {
        "system": "phone",
        "value": phone.number,
        "use": "home" if phone.use == "PRN" else "work",
    }


def _coding(coded: Any, system_map: dict[str, str] | None = None) -> dict[str, Any]:
    systems = system_map or {}
    system = systems.get(coded.system, f"urn:oid:fake-hl7:{coded.system}")
    if coded.system == "I10":
        system = "http://hl7.org/fhir/sid/icd-10-cm"
    elif coded.system == "LN":
        system = "http://loinc.org"
    elif coded.system == "RXNORM":
        system = "http://www.nlm.nih.gov/research/umls/rxnorm"
    elif coded.system == "SCT":
        system = "http://snomed.info/sct"
    elif coded.system == "CDCREC":
        system = "urn:oid:2.16.840.1.113883.6.238"
    elif coded.system == "ISO639":
        system = "urn:ietf:bcp:47"
    return {"system": system, "code": coded.code, "display": coded.display}


def _codeable(coded: Any) -> dict[str, Any]:
    return {"coding": [_coding(coded)], "text": coded.display}


def _patient(case: ClinicalCase) -> dict[str, Any]:
    sex_map = {"F": "female", "M": "male", "O": "other", "U": "unknown"}
    return {
        "resourceType": "Patient",
        "id": case.patient_id,
        "meta": {"versionId": "1", "lastUpdated": _iso(case.message_datetime)},
        "identifier": [
            {
                "use": "usual",
                "type": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v2-0203",
                            "code": "MR",
                            "display": "Medical record number",
                        }
                    ]
                },
                "system": "urn:oid:fake-hl7:mrn",
                "value": case.mrn,
            },
            {
                "use": "secondary",
                "type": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v2-0203",
                            "code": "SS",
                            "display": "Social Security number",
                        }
                    ]
                },
                "system": "http://hl7.org/fhir/sid/us-ssn",
                "value": case.ssn,
            },
        ],
        "active": True,
        "name": [_human_name(case.patient_name)],
        "telecom": [
            _telecom_phone(case.phone_home),
            {"system": "email", "value": case.email, "use": "home"},
            _telecom_phone(case.phone_business),
        ],
        "gender": sex_map.get(case.sex.code, "unknown"),
        "birthDate": _date_only(case.date_of_birth),
        "address": [_address(case.address)],
        "maritalStatus": _codeable(case.marital_status),
        "communication": [
            {
                "language": _codeable(case.language),
                "preferred": True,
            }
        ],
    }


def _encounter(case: ClinicalCase, event: str) -> dict[str, Any]:
    status = "completed" if event == "A03" else "in-progress"
    class_map = {
        "I": ("IMP", "inpatient encounter"),
        "O": ("AMB", "ambulatory"),
        "E": ("EMER", "emergency"),
        "B": ("OBSENC", "observation encounter"),
    }
    class_code, class_display = class_map.get(case.patient_class.code, ("IMP", "inpatient encounter"))
    period: dict[str, Any] = {"start": _iso(case.admit_datetime)}
    if case.discharge_datetime:
        period["end"] = _iso(case.discharge_datetime)

    return {
        "resourceType": "Encounter",
        "id": str(uuid4()),
        "identifier": [
            {
                "system": "urn:oid:fake-hl7:visit",
                "value": case.visit_number,
            }
        ],
        "status": status,
        "class": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                        "code": class_code,
                        "display": class_display,
                    }
                ]
            }
        ],
        "subject": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "actualPeriod": period,
        "serviceProvider": {"display": case.facility_name},
        "location": [
            {
                "location": {
                    "display": f"{case.location_point_of_care}-{case.location_room}-{case.location_bed}"
                },
                "status": "active" if event != "A03" else "completed",
            }
        ],
        "participant": [
            {
                "type": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType",
                                "code": "ATND",
                                "display": "attender",
                            }
                        ]
                    }
                ],
                "actor": {
                    "display": case.attending_name.display,
                    "identifier": {
                        "system": "http://hl7.org/fhir/sid/us-npi",
                        "value": case.attending_npi,
                    },
                },
            }
        ],
    }


def _observation(case: ClinicalCase, obs: ObservationFact) -> dict[str, Any]:
    return {
        "resourceType": "Observation",
        "id": str(uuid4()),
        "status": "final" if obs.status.code == "F" else "preliminary",
        "category": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                        "code": "laboratory",
                        "display": "Laboratory",
                    }
                ]
            }
        ],
        "code": {
            "coding": [
                {
                    "system": "http://loinc.org",
                    "code": obs.code,
                    "display": obs.name,
                }
            ],
            "text": obs.name,
        },
        "subject": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "effectiveDateTime": _iso(case.event_datetime),
        "issued": _iso(case.message_datetime),
        "valueQuantity": {
            "value": obs.value,
            "unit": obs.unit,
            "system": "http://unitsofmeasure.org",
            "code": obs.unit,
        },
        "interpretation": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                        "code": obs.flag.code,
                        "display": obs.flag.display,
                    }
                ]
            }
        ],
        "referenceRange": [
            {
                "low": {
                    "value": obs.ref_low,
                    "unit": obs.unit,
                    "system": "http://unitsofmeasure.org",
                    "code": obs.unit,
                },
                "high": {
                    "value": obs.ref_high,
                    "unit": obs.unit,
                    "system": "http://unitsofmeasure.org",
                    "code": obs.unit,
                },
            }
        ],
    }


def _coverage(case: ClinicalCase) -> dict[str, Any]:
    return {
        "resourceType": "Coverage",
        "id": str(uuid4()),
        "identifier": [
            {
                "system": "urn:oid:fake-hl7:policy",
                "value": case.policy_number,
            }
        ],
        "status": "active",
        "kind": "insurance",
        "type": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                    "code": "HIP",
                    "display": "health insurance plan policy",
                }
            ]
        },
        "subscriber": {"reference": f"Patient/{case.patient_id}"},
        "subscriberId": [{"value": case.policy_number}],
        "beneficiary": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "relationship": _codeable(case.insured_relationship),
        "period": {
            "start": _date_only(case.admit_datetime.replace(year=case.admit_datetime.year - 1)),
            "end": _date_only(case.admit_datetime.replace(year=case.admit_datetime.year + 1)),
        },
        "insurer": {"display": case.insurance_company_name},
        "class": [
            {
                "type": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/coverage-class",
                            "code": "group",
                        }
                    ]
                },
                "value": case.insurance_group_number,
                "name": case.insurance_group_name,
            },
            {
                "type": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/coverage-class",
                            "code": "plan",
                        }
                    ]
                },
                "value": case.insurance_plan_id,
            },
        ],
    }


def _allergy(case: ClinicalCase) -> dict[str, Any]:
    criticality = {"SV": "high", "MO": "low", "MI": "low"}.get(case.allergy_severity.code, "low")
    return {
        "resourceType": "AllergyIntolerance",
        "id": str(uuid4()),
        "clinicalStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                    "code": "active",
                }
            ]
        },
        "verificationStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification",
                    "code": "confirmed",
                }
            ]
        },
        "type": "allergy",
        "category": ["medication"] if case.allergy_type.code == "DA" else ["food"],
        "criticality": criticality,
        "code": _codeable(case.allergen),
        "patient": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "reaction": [
            {
                "manifestation": [
                    {
                        "concept": {
                            "text": case.allergy_reaction,
                        }
                    }
                ],
                "severity": {
                    "SV": "severe",
                    "MO": "moderate",
                    "MI": "mild",
                }.get(case.allergy_severity.code, "moderate"),
            }
        ],
    }


def _condition(case: ClinicalCase) -> dict[str, Any]:
    return {
        "resourceType": "Condition",
        "id": str(uuid4()),
        "clinicalStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                    "code": "active",
                }
            ]
        },
        "verificationStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                    "code": "confirmed",
                }
            ]
        },
        "category": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                        "code": "encounter-diagnosis",
                        "display": "Encounter Diagnosis",
                    }
                ]
            }
        ],
        "code": _codeable(case.diagnosis),
        "subject": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "onsetDateTime": _iso(case.diagnosis_datetime),
        "recordedDate": _iso(case.message_datetime),
    }


def _related_person(case: ClinicalCase) -> dict[str, Any]:
    return {
        "resourceType": "RelatedPerson",
        "id": str(uuid4()),
        "patient": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "relationship": [_codeable(case.nk1_relationship)],
        "name": [_human_name(case.nk1_name)],
        "telecom": [_telecom_phone(case.nk1_phone)],
        "address": [_address(case.nk1_address)],
    }


def _diagnostic_report(
    case: ClinicalCase, observation_ids: list[str]
) -> dict[str, Any]:
    return {
        "resourceType": "DiagnosticReport",
        "id": str(uuid4()),
        "identifier": [
            {
                "system": "urn:oid:fake-hl7:placer",
                "value": case.placer_order_number,
            }
        ],
        "status": "final",
        "category": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/v2-0074",
                        "code": "LAB",
                        "display": "Laboratory",
                    }
                ]
            }
        ],
        "code": {
            "coding": [
                {
                    "system": "http://loinc.org",
                    "code": "24323-8",
                    "display": "Comprehensive metabolic panel",
                }
            ],
            "text": "Comprehensive metabolic panel",
        },
        "subject": {"reference": f"Patient/{case.patient_id}", "display": case.display_name()},
        "effectiveDateTime": _iso(case.event_datetime),
        "issued": _iso(case.message_datetime),
        "result": [{"reference": f"Observation/{oid}"} for oid in observation_ids],
    }


def _entry(resource: dict[str, Any]) -> dict[str, Any]:
    rtype = resource["resourceType"]
    rid = resource["id"]
    return {
        "fullUrl": f"urn:uuid:{rid}",
        "resource": resource,
    }


def build_fhir_bundle(
    case: ClinicalCase,
    profile: str,
    event: str,
) -> dict[str, Any]:
    """Build a FHIR R5 collection Bundle matching the profile."""
    resources: list[dict[str, Any]] = []

    patient = _patient(case)
    resources.append(patient)

    if profile == "oru-r01":
        encounter = _encounter(case, "A01")
        resources.append(encounter)
        obs_resources = [_observation(case, obs) for obs in case.observations]
        resources.extend(obs_resources)
        report = _diagnostic_report(case, [o["id"] for o in obs_resources])
        resources.append(report)
    elif profile == "fhir":
        resources.append(_encounter(case, event or "A01"))
        # Plan: Patient, Encounter, Observation, Coverage for fhir profile
        if case.observations:
            resources.append(_observation(case, case.observations[0]))
        resources.append(_coverage(case))
    else:
        # ADT profiles: full clinical set
        resources.append(_encounter(case, event))
        resources.append(_allergy(case))
        resources.append(_condition(case))
        resources.append(_related_person(case))
        resources.append(_coverage(case))
        if case.observations:
            resources.append(_observation(case, case.observations[0]))

    return {
        "resourceType": "Bundle",
        "id": str(uuid4()),
        "meta": {
            "lastUpdated": _iso(case.message_datetime),
            "profile": [f"http://hl7.org/fhir/{FHIR_VERSION}/StructureDefinition/Bundle"],
        },
        "type": "collection",
        "timestamp": _iso(case.message_datetime),
        "entry": [_entry(r) for r in resources],
    }


def fhir_summary_fields(resource: dict[str, Any]) -> dict[str, Any]:
    """Extract main human-readable fields for the review UI."""
    rtype = resource.get("resourceType", "")
    if rtype == "Patient":
        name = resource.get("name", [{}])[0]
        given = " ".join(name.get("given", []))
        return {
            "name": f"{given} {name.get('family', '')}".strip(),
            "gender": resource.get("gender"),
            "birthDate": resource.get("birthDate"),
            "mrn": next(
                (
                    i.get("value")
                    for i in resource.get("identifier", [])
                    if i.get("type", {}).get("coding", [{}])[0].get("code") == "MR"
                ),
                None,
            ),
        }
    if rtype == "Encounter":
        return {
            "status": resource.get("status"),
            "class": resource.get("class", [{}])[0].get("coding", [{}])[0].get("display"),
            "period": resource.get("actualPeriod"),
            "location": resource.get("location", [{}])[0].get("location", {}).get("display"),
        }
    if rtype == "Observation":
        return {
            "code": resource.get("code", {}).get("text"),
            "value": resource.get("valueQuantity"),
            "status": resource.get("status"),
            "interpretation": resource.get("interpretation", [{}])[0]
            .get("coding", [{}])[0]
            .get("display"),
        }
    if rtype == "Coverage":
        return {
            "status": resource.get("status"),
            "insurer": resource.get("insurer", {}).get("display"),
            "policy": resource.get("identifier", [{}])[0].get("value"),
        }
    if rtype == "AllergyIntolerance":
        return {
            "code": resource.get("code", {}).get("text"),
            "criticality": resource.get("criticality"),
            "category": resource.get("category"),
        }
    if rtype == "Condition":
        return {
            "code": resource.get("code", {}).get("text"),
            "onset": resource.get("onsetDateTime"),
            "status": resource.get("clinicalStatus", {})
            .get("coding", [{}])[0]
            .get("code"),
        }
    if rtype == "RelatedPerson":
        name = resource.get("name", [{}])[0]
        given = " ".join(name.get("given", []))
        return {
            "name": f"{given} {name.get('family', '')}".strip(),
            "relationship": resource.get("relationship", [{}])[0].get("text"),
        }
    if rtype == "DiagnosticReport":
        return {
            "code": resource.get("code", {}).get("text"),
            "status": resource.get("status"),
            "issued": resource.get("issued"),
            "resultCount": len(resource.get("result", [])),
        }
    return {"id": resource.get("id")}

"""Render a ClinicalCase into HL7 v2.9.1 ER7 text and a labeled field tree."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fake_hl7.facts import ClinicalCase, CodedValue, ObservationFact, PersonName
from fake_hl7.v2.catalog import PROFILE_SEGMENTS, SEGMENT_FIELDS

FIELD_SEP = "|"
COMPONENT_SEP = "^"
REPETITION_SEP = "~"
ESCAPE = "\\"
SUBCOMPONENT_SEP = "&"
ENCODING = f"{COMPONENT_SEP}{REPETITION_SEP}{ESCAPE}{SUBCOMPONENT_SEP}"
VERSION = "2.9.1"


def _ts(when: datetime | None) -> str:
    if when is None:
        return ""
    return when.strftime("%Y%m%d%H%M%S")


def _date(when: datetime | None) -> str:
    if when is None:
        return ""
    return when.strftime("%Y%m%d")


def _cwe(coded: CodedValue) -> str:
    return COMPONENT_SEP.join([coded.code, coded.display, coded.system])


def _xpn(name: PersonName) -> str:
    return COMPONENT_SEP.join(
        [name.family, name.given, name.middle, name.suffix, name.prefix]
    )


def _xad(case_address: Any) -> str:
    return COMPONENT_SEP.join(
        [
            case_address.street,
            "",
            case_address.city,
            case_address.state,
            case_address.zip,
            case_address.country,
        ]
    )


def _xtn(phone: Any, email: str = "") -> str:
    # XTN: telephone^use^equipment^email^^^^local
    number = phone.number
    area = number[:3] if len(number) >= 10 else ""
    local = number[3:] if len(number) >= 10 else number
    return COMPONENT_SEP.join(
        [
            number,
            phone.use,
            "PH",
            email,
            "1",
            area,
            local,
        ]
    )


def _cx(id_number: str, id_type: str = "MR", authority: str = "HOSPITAL") -> str:
    return COMPONENT_SEP.join([id_number, "", "", authority, id_type])


def _xon(name: str) -> str:
    return name


def _field_tree(segment: str, values: list[str]) -> dict[str, Any]:
    defs = SEGMENT_FIELDS.get(segment, [])
    fields: list[dict[str, Any]] = []
    for definition in defs:
        index = definition["index"]
        # values is 0-based for field 1
        raw = values[index - 1] if index - 1 < len(values) else ""
        components = raw.split(COMPONENT_SEP) if raw else []
        fields.append(
            {
                "index": index,
                "name": definition["name"],
                "value": raw,
                "components": components,
                "componentNames": definition["components"],
            }
        )
    return {"name": segment, "fields": fields}


def _msh(case: ClinicalCase, message_code: str, trigger: str, structure: str) -> list[str]:
    # MSH fields: after segment name, field 1 is separator (implicit in join),
    # but we store values starting at field 1 for the tree.
    return [
        FIELD_SEP,  # MSH-1
        ENCODING,  # MSH-2
        case.sending_application,  # MSH-3
        case.sending_facility,  # MSH-4
        case.receiving_application,  # MSH-5
        case.receiving_facility,  # MSH-6
        _ts(case.message_datetime),  # MSH-7
        "",  # MSH-8 Security
        COMPONENT_SEP.join([message_code, trigger, structure]),  # MSH-9
        case.message_control_id,  # MSH-10
        "P",  # MSH-11
        VERSION,  # MSH-12
        "1",  # MSH-13
        "",  # MSH-14
        "AL",  # MSH-15
        "NE",  # MSH-16
        "USA",  # MSH-17
        "UTF-8",  # MSH-18
        _cwe(case.language),  # MSH-19
        "",  # MSH-20
        f"FAKE-HL7^{case.sending_facility}",  # MSH-21
    ]


def _evn(case: ClinicalCase, event: str) -> list[str]:
    return [
        event,  # EVN-1
        _ts(case.message_datetime),  # EVN-2
        "",  # EVN-3
        _cwe(case.event_reason),  # EVN-4
        case.operator_id,  # EVN-5
        _ts(case.event_occurred or case.event_datetime),  # EVN-6
        case.sending_facility,  # EVN-7
    ]


def _pid(case: ClinicalCase) -> list[str]:
    mother = case.mothers_maiden or PersonName(family="", given="")
    return [
        "1",  # PID-1
        _cx(case.mrn, "MR"),  # PID-2 (deprecated but populated)
        _cx(case.mrn, "MR"),  # PID-3
        "",  # PID-4
        _xpn(case.patient_name),  # PID-5
        _xpn(mother),  # PID-6
        _ts(case.date_of_birth),  # PID-7
        _cwe(case.sex),  # PID-8
        "",  # PID-9
        _cwe(case.race),  # PID-10
        _xad(case.address),  # PID-11
        "",  # PID-12
        _xtn(case.phone_home, case.email),  # PID-13
        _xtn(case.phone_business),  # PID-14
        _cwe(case.language),  # PID-15
        _cwe(case.marital_status),  # PID-16
        _cwe(case.religion),  # PID-17
        _cx(case.account_number, "AN"),  # PID-18
        case.ssn,  # PID-19
        "",  # PID-20
        "",  # PID-21
        _cwe(case.ethnicity),  # PID-22
        case.birth_place,  # PID-23
        case.multiple_birth_indicator,  # PID-24
        case.birth_order,  # PID-25
        _cwe(case.citizenship),  # PID-26
        _cwe(case.veterans_military_status),  # PID-27
        _cwe(case.nationality),  # PID-28
        "",  # PID-29
        case.patient_death_indicator,  # PID-30
        "N",  # PID-31
        "US",  # PID-32
        _ts(case.message_datetime),  # PID-33
        case.sending_facility,  # PID-34
        _cwe(case.species),  # PID-35
        _cwe(case.breed) if case.breed.code else "",  # PID-36
        case.strain,  # PID-37
        _cwe(case.production_class) if case.production_class.code else "",  # PID-38
        _cwe(case.tribal_citizenship) if case.tribal_citizenship.code else "",  # PID-39
    ]


def _pd1(case: ClinicalCase) -> list[str]:
    return [
        "S",  # PD1-1 Living Dependency
        _cwe(case.living_arrangement),  # PD1-2
        _xon(case.facility_name),  # PD1-3
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),  # PD1-4
        _cwe(case.student_status),  # PD1-5
        _cwe(case.handicap),  # PD1-6
        _cwe(case.living_will),  # PD1-7
        _cwe(case.organ_donor),  # PD1-8
        "N",  # PD1-9
        "",  # PD1-10
        "O",  # PD1-11 Publicity
        "N",  # PD1-12
        _date(case.admit_datetime),  # PD1-13
        "",  # PD1-14
        "Y",  # PD1-15 Advance Directive
        "A",  # PD1-16 Immunization Registry Status
        _date(case.admit_datetime),  # PD1-17
        _date(case.admit_datetime),  # PD1-18
        "",  # PD1-19
        "",  # PD1-20
        "",  # PD1-21
    ]


def _nk1(case: ClinicalCase) -> list[str]:
    return [
        "1",
        _xpn(case.nk1_name),
        _cwe(case.nk1_relationship),
        _xad(case.nk1_address),
        _xtn(case.nk1_phone),
        "",
        _cwe(CodedValue("C", "Emergency Contact", "HL70131")),
        _date(case.admit_datetime),
        "",
        "",
        "",
        "",
        "",
        _cwe(case.marital_status),
        "",
        "",
        "S",
        "",
        _cwe(case.citizenship),
        _cwe(case.language),
        _cwe(case.living_arrangement),
        "O",
        "N",
        _cwe(case.student_status),
        _cwe(case.religion),
        "",
        _cwe(case.nationality),
        _cwe(case.ethnicity),
        "",
        _xpn(case.nk1_name),
        _xtn(case.nk1_phone),
        _xad(case.nk1_address),
        "",
        "",
        _cwe(case.race),
        _cwe(case.handicap),
        "",
    ]


def _pv1(case: ClinicalCase, event: str) -> list[str]:
    discharge_ts = _ts(case.discharge_datetime) if event == "A03" else ""
    disposition = _cwe(case.discharge_disposition) if event == "A03" else ""
    return [
        "1",
        _cwe(case.patient_class),
        COMPONENT_SEP.join(
            [
                case.location_point_of_care,
                case.location_room,
                case.location_bed,
                case.location_facility,
            ]
        ),
        "A",  # Admission Type
        "",
        "",
        COMPONENT_SEP.join(
            [
                case.attending_npi,
                case.attending_name.family,
                case.attending_name.given,
                "",
                "",
                "",
                "",
                "",
                "NPI",
            ]
        ),
        COMPONENT_SEP.join(
            [case.referring_npi, case.referring_name.family, case.referring_name.given]
        ),
        "",
        "MED",
        "",
        "N",
        "R",
        _cwe(case.admit_source),
        "A0",
        case.vip_indicator,
        COMPONENT_SEP.join(
            [case.admitting_npi, case.admitting_name.family, case.admitting_name.given]
        ),
        case.patient_class.code,
        _cx(case.visit_number, "VN"),
        "P",
        "H",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        disposition,
        "HOME" if event == "A03" else "",
        _cwe(CodedValue("REG", "Regular diet", "HL70113")),
        case.location_facility,
        "O",
        "A",
        "",
        "",
        _ts(case.admit_datetime),
        discharge_ts,
        "0.00",
        "1250.00",
        "0.00",
        "0.00",
        "",
        "V",
        "",
    ]


def _pv2(case: ClinicalCase) -> list[str]:
    return [
        "",
        _cwe(CodedValue("PR", "Private", "HL70129")),
        COMPONENT_SEP.join(["", case.pv2_admit_reason, ""]),
        COMPONENT_SEP.join(["", case.pv2_transfer_reason, ""]),
        "None",
        "N/A",
        "",
        _ts(case.admit_datetime),
        _ts(case.expected_discharge),
        case.expected_los,
        "",
        case.visit_description,
        COMPONENT_SEP.join(
            [case.referring_npi, case.referring_name.family, case.referring_name.given]
        ),
        "",
        "N",
        "",
        "",
        "",
        "N",
        "1",
        "O",
        "N",
        _xon(case.facility_name),
        "A",
        "R",
        "",
        case.discharge_disposition.code,
        _date(case.admit_datetime),
        "",
        "",
        "",
        "",
        "",
        "N",
        "N",
        "N",
        "N",
    ]


def _al1(case: ClinicalCase) -> list[str]:
    return [
        "1",
        _cwe(case.allergy_type),
        _cwe(case.allergen),
        _cwe(case.allergy_severity),
        case.allergy_reaction,
        _date(case.admit_datetime),
    ]


def _dg1(case: ClinicalCase) -> list[str]:
    return [
        "1",
        "I10",
        _cwe(case.diagnosis),
        case.diagnosis.display,
        _ts(case.diagnosis_datetime),
        "A",  # Admitting
        "",
        "",
        "Y",
        "",
        "",
        "",
        "",
        "",
        "1",
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),
        "C",
        "N",
        _ts(case.diagnosis_datetime),
        case.diagnosis.code,
        "A",
    ]


def _gt1(case: ClinicalCase) -> list[str]:
    return [
        "1",
        _cx(case.guarantor_ssn, "SS"),
        _xpn(case.guarantor_name),
        "",
        _xad(case.guarantor_address),
        _xtn(case.guarantor_phone),
        "",
        "",
        "",
        "P",
        _cwe(case.guarantor_relationship),
        case.guarantor_ssn,
        _date(case.admit_datetime),
        "",
        "1",
        _xon("Self Employed"),
        _xad(case.guarantor_address),
        _xtn(case.guarantor_phone),
        "",
        _cwe(CodedValue("1", "Full-time", "HL70066")),
        "",
    ]


def _in1(case: ClinicalCase) -> list[str]:
    return [
        "1",
        COMPONENT_SEP.join([case.insurance_plan_id, "Commercial", "HL70072"]),
        _cx(case.insurance_plan_id, "SN"),
        _xon(case.insurance_company_name),
        _xad(case.insurance_company_address),
        "",
        _xtn(case.insurance_company_phone),
        case.insurance_group_number,
        _xon(case.insurance_group_name),
        "",
        "",
        _date(case.admit_datetime.replace(year=case.admit_datetime.year - 1)),
        _date(case.admit_datetime.replace(year=case.admit_datetime.year + 1)),
        "",
        "PP",
        _xpn(case.insured_name),
        _cwe(case.insured_relationship),
        _ts(case.date_of_birth),
        _xad(case.address),
        "Y",
        "CO",
        "1",
        "Y",
        _date(case.admit_datetime),
        "Y",
        _date(case.admit_datetime),
        "Y",
        "",
        _ts(case.admit_datetime),
        COMPONENT_SEP.join(
            [case.operator_id, "Operator", "System"]
        ),
        "S",
        "A",
        "1",
        "0",
        case.insurance_plan_id,
        case.policy_number,
        "500.00",
        "1000000.00",
        "365",
        "450.00",
        "850.00",
        _cwe(CodedValue("1", "Full-time", "HL70066")),
        _cwe(case.sex),
        _xad(case.address),
        "VERIFIED",
        "",
        "M",
        _cwe(case.handicap),
        case.mrn,
    ]


def _obr(case: ClinicalCase) -> list[str]:
    return [
        "1",
        COMPONENT_SEP.join([case.placer_order_number, case.sending_facility]),
        COMPONENT_SEP.join([case.filler_order_number, "LAB"]),
        COMPONENT_SEP.join(["24323-8", "Comprehensive metabolic panel", "LN"]),
        "R",
        _ts(case.admit_datetime),
        _ts(case.event_datetime),
        _ts(case.event_datetime),
        "",
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),
        "L",
        "",
        case.pv2_admit_reason or "Routine labs",
        _ts(case.event_datetime),
        "BLDV",
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),
        _xtn(case.phone_business),
        "",
        "",
        "",
        "",
        _ts(case.message_datetime),
        "",
        "CH",
        "F",
        "",
        "",
        "",
        "",
        "",
        _cwe(case.diagnosis),
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),
    ]


def _obx(case: ClinicalCase, obs: ObservationFact, set_id: int) -> list[str]:
    return [
        str(set_id),
        "NM",
        COMPONENT_SEP.join([obs.code, obs.name, "LN"]),
        "1",
        str(obs.value),
        COMPONENT_SEP.join([obs.unit, obs.unit, "UCUM"]),
        f"{obs.ref_low}-{obs.ref_high}",
        _cwe(obs.flag),
        "",
        "A",
        obs.status.code,
        _date(case.admit_datetime),
        "",
        _ts(case.event_datetime),
        COMPONENT_SEP.join(["LAB", case.facility_name, "L"]),
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),
        "",
        "",
        _ts(case.message_datetime),
    ]


def _obx_vitals(case: ClinicalCase) -> list[str]:
    """Single OBX for ADT profiles (height or weight style vital)."""
    return [
        "1",
        "NM",
        COMPONENT_SEP.join(["8302-2", "Body height", "LN"]),
        "1",
        "170",
        COMPONENT_SEP.join(["cm", "cm", "UCUM"]),
        "150-200",
        _cwe(CodedValue("N", "Normal", "HL70078")),
        "",
        "A",
        "F",
        _date(case.admit_datetime),
        "",
        _ts(case.admit_datetime),
        COMPONENT_SEP.join(["NUR", case.facility_name, "L"]),
        COMPONENT_SEP.join(
            [case.attending_npi, case.attending_name.family, case.attending_name.given]
        ),
        "",
        "",
        _ts(case.message_datetime),
    ]


def _join_segment(name: str, fields: list[str]) -> str:
    """Join a segment. MSH embeds field separator as MSH-1."""
    if name == "MSH":
        # ER7: MSH|<encoding>|... where MSH-1 is the | after MSH
        # fields[0] is FIELD_SEP itself; skip putting it as a value twice.
        body = fields[1:]  # encoding onwards
        return f"MSH{FIELD_SEP}{FIELD_SEP.join(body)}"
    return f"{name}{FIELD_SEP}{FIELD_SEP.join(fields)}"


def render_v2(
    case: ClinicalCase,
    profile: str,
    event: str,
) -> tuple[str, list[dict[str, Any]]]:
    """Return (er7_string, segments_tree) for the given profile."""
    segments_needed = PROFILE_SEGMENTS.get(profile, PROFILE_SEGMENTS["adt-a01"])

    if profile == "oru-r01":
        message_code, trigger, structure = "ORU", "R01", "ORU_R01"
        event = "R01"
    elif profile == "fhir":
        message_code, trigger, structure = "ADT", "A01", "ADT_A01"
        event = "A01"
    else:
        message_code = "ADT"
        trigger = event
        structure = f"ADT_{event}"

    built: list[tuple[str, list[str]]] = []

    for seg in segments_needed:
        if seg == "MSH":
            built.append((seg, _msh(case, message_code, trigger, structure)))
        elif seg == "EVN":
            built.append((seg, _evn(case, event if event != "R01" else "A01")))
        elif seg == "PID":
            built.append((seg, _pid(case)))
        elif seg == "PD1":
            built.append((seg, _pd1(case)))
        elif seg == "NK1":
            built.append((seg, _nk1(case)))
        elif seg == "PV1":
            built.append((seg, _pv1(case, event)))
        elif seg == "PV2":
            built.append((seg, _pv2(case)))
        elif seg == "AL1":
            built.append((seg, _al1(case)))
        elif seg == "DG1":
            built.append((seg, _dg1(case)))
        elif seg == "GT1":
            built.append((seg, _gt1(case)))
        elif seg == "IN1":
            built.append((seg, _in1(case)))
        elif seg == "OBR":
            built.append((seg, _obr(case)))
        elif seg == "OBX":
            if profile == "oru-r01":
                for i, obs in enumerate(case.observations, start=1):
                    built.append((seg, _obx(case, obs, i)))
            else:
                built.append((seg, _obx_vitals(case)))

    lines = [_join_segment(name, fields) for name, fields in built]
    er7 = "\r".join(lines)
    tree = [_field_tree(name, fields) for name, fields in built]
    return er7, tree

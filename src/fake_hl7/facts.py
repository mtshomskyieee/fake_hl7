"""Shared clinical fact set used to build matching HL7 v2 and FHIR records."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from faker import Faker

from fake_hl7.faker_ext import Hl7Provider


@dataclass
class PersonName:
    family: str
    given: str
    middle: str = ""
    prefix: str = ""
    suffix: str = ""

    @property
    def display(self) -> str:
        parts = [p for p in (self.prefix, self.given, self.middle, self.family, self.suffix) if p]
        return " ".join(parts)


@dataclass
class Address:
    street: str
    city: str
    state: str
    zip: str
    country: str = "USA"


@dataclass
class Phone:
    number: str
    use: str = "PRN"  # primary residence number


@dataclass
class CodedValue:
    code: str
    display: str
    system: str

    def as_tuple(self) -> tuple[str, str, str]:
        return self.code, self.display, self.system


@dataclass
class ObservationFact:
    code: str
    name: str
    unit: str
    value: float
    ref_low: float
    ref_high: float
    flag: CodedValue
    status: CodedValue


@dataclass
class ClinicalCase:
    """One coherent patient chart used by both generators."""

    id: str
    message_control_id: str
    patient_id: str
    mrn: str
    ssn: str
    account_number: str
    visit_number: str
    patient_name: PersonName
    date_of_birth: datetime
    sex: CodedValue
    race: CodedValue
    ethnicity: CodedValue
    marital_status: CodedValue
    religion: CodedValue
    language: CodedValue
    address: Address
    phone_home: Phone
    phone_business: Phone
    email: str
    attending_npi: str
    attending_name: PersonName
    referring_npi: str
    referring_name: PersonName
    admitting_npi: str
    admitting_name: PersonName
    patient_class: CodedValue
    admit_source: CodedValue
    discharge_disposition: CodedValue
    facility_name: str
    sending_application: str
    sending_facility: str
    receiving_application: str
    receiving_facility: str
    location_point_of_care: str
    location_room: str
    location_bed: str
    location_facility: str
    admit_datetime: datetime
    discharge_datetime: datetime | None
    event_datetime: datetime
    message_datetime: datetime
    nk1_name: PersonName
    nk1_relationship: CodedValue
    nk1_phone: Phone
    nk1_address: Address
    allergy_type: CodedValue
    allergen: CodedValue
    allergy_severity: CodedValue
    allergy_reaction: str
    diagnosis: CodedValue
    diagnosis_datetime: datetime
    guarantor_name: PersonName
    guarantor_relationship: CodedValue
    guarantor_phone: Phone
    guarantor_address: Address
    guarantor_ssn: str
    insurance_plan_id: str
    insurance_company_name: str
    insurance_company_address: Address
    insurance_company_phone: Phone
    insurance_group_number: str
    insurance_group_name: str
    insured_name: PersonName
    insured_relationship: CodedValue
    policy_number: str
    placer_order_number: str
    filler_order_number: str
    observations: list[ObservationFact] = field(default_factory=list)
    living_arrangement: CodedValue = field(
        default_factory=lambda: CodedValue("A", "Alone", "HL70009")
    )
    primary_language: CodedValue = field(
        default_factory=lambda: CodedValue("eng", "English", "ISO639")
    )
    student_status: CodedValue = field(
        default_factory=lambda: CodedValue("N", "Not a student", "HL70231")
    )
    handicap: CodedValue = field(
        default_factory=lambda: CodedValue("N", "No", "HL70000")
    )
    living_will: CodedValue = field(
        default_factory=lambda: CodedValue("Y", "Yes", "HL70000")
    )
    organ_donor: CodedValue = field(
        default_factory=lambda: CodedValue("N", "No", "HL70000")
    )
    vip_indicator: str = "N"
    birth_place: str = ""
    mothers_maiden: PersonName | None = None
    patient_death_indicator: str = "N"
    multiple_birth_indicator: str = "N"
    birth_order: str = "1"
    citizenship: CodedValue = field(
        default_factory=lambda: CodedValue("US", "United States", "ISO3166")
    )
    veterans_military_status: CodedValue = field(
        default_factory=lambda: CodedValue("N", "Not a veteran", "HL70000")
    )
    nationality: CodedValue = field(
        default_factory=lambda: CodedValue("US", "United States", "ISO3166")
    )
    species: CodedValue = field(
        default_factory=lambda: CodedValue("Homo sapiens", "Human", "SCT")
    )
    breed: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    strain: str = ""
    production_class: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    tribal_citizenship: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    sex_phenotype: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    gender_identity: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    pronoun: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    name_to_use: CodedValue = field(
        default_factory=lambda: CodedValue("", "", "")
    )
    event_reason: CodedValue = field(
        default_factory=lambda: CodedValue("01", "Patient request", "HL70062")
    )
    operator_id: str = "OP001"
    event_occurred: datetime | None = None
    pv2_admit_reason: str = ""
    pv2_transfer_reason: str = ""
    expected_discharge: datetime | None = None
    expected_los: str = "3"
    visit_description: str = "Acute care admission"
    status: CodedValue = field(
        default_factory=lambda: CodedValue("A", "Active", "HL70141")
    )

    def display_name(self) -> str:
        return self.patient_name.display

    def trigger(self, event: str) -> str:
        if event.startswith("R"):
            return f"ORU^{event}"
        return f"ADT^{event}"


def _coded(tuple_value: tuple[str, str, str]) -> CodedValue:
    return CodedValue(*tuple_value)


def _name(fake: Faker, sex: str | None = None) -> PersonName:
    if sex == "F":
        first = fake.first_name_female()
    elif sex == "M":
        first = fake.first_name_male()
    else:
        first = fake.first_name()
    return PersonName(
        family=fake.last_name(),
        given=first,
        middle=fake.first_name()[0],
        prefix=fake.prefix() if fake.boolean(chance_of_getting_true=20) else "",
        suffix=fake.suffix() if fake.boolean(chance_of_getting_true=10) else "",
    )


def _address(fake: Faker) -> Address:
    return Address(
        street=fake.street_address(),
        city=fake.city(),
        state=fake.state_abbr(),
        zip=fake.zipcode(),
        country="USA",
    )


def _phone(fake: Faker, use: str = "PRN") -> Phone:
    # Digits only for HL7 XTN component 1 / 7 style.
    digits = "".join(ch for ch in fake.phone_number() if ch.isdigit())
    if len(digits) < 10:
        digits = fake.numerify("##########")
    return Phone(number=digits[:10], use=use)


def build_case(seed: int | None = None, event: str = "A01") -> ClinicalCase:
    """Create a coherent ClinicalCase. Optional seed makes output deterministic."""
    fake = Faker("en_US")
    fake.add_provider(Hl7Provider)
    if seed is not None:
        Faker.seed(seed)
        fake.seed_instance(seed)

    sex_t = fake.hl7_sex()
    sex_code = sex_t[0]
    now = datetime.now(UTC).replace(tzinfo=None)
    admit = now - timedelta(hours=fake.random_int(min=1, max=72))
    discharge: datetime | None = None
    if event == "A03":
        discharge = admit + timedelta(hours=fake.random_int(min=12, max=120))

    observations_raw = fake.hl7_lab_panel()
    observations = [
        ObservationFact(
            code=row["code"],
            name=row["name"],
            unit=row["unit"],
            value=row["value"],
            ref_low=row["ref_low"],
            ref_high=row["ref_high"],
            flag=_coded(row["flag"]),
            status=_coded(row["status"]),
        )
        for row in observations_raw
    ]

    patient_name = _name(fake, sex_code)
    attending = _name(fake, "M")
    referring = _name(fake)
    admitting = _name(fake)
    nk1 = _name(fake)
    guarantor = _name(fake)
    insured = PersonName(
        family=patient_name.family,
        given=patient_name.given,
        middle=patient_name.middle,
    )

    case = ClinicalCase(
        id=str(uuid4()),
        message_control_id=fake.hl7_message_control_id(),
        patient_id=str(uuid4()),
        mrn=fake.hl7_mrn(),
        ssn=fake.ssn().replace("-", ""),
        account_number=fake.hl7_account_number(),
        visit_number=fake.hl7_visit_number(),
        patient_name=patient_name,
        date_of_birth=datetime.combine(
            fake.date_of_birth(minimum_age=1, maximum_age=95), datetime.min.time()
        ),
        sex=_coded(sex_t),
        race=_coded(("2106-3", "White", "CDCREC")),
        ethnicity=_coded(("2186-5", "Not Hispanic or Latino", "CDCREC")),
        marital_status=_coded(fake.hl7_marital_status()),
        religion=_coded(("OTH", "Other", "HL70006")),
        language=_coded(("eng", "English", "ISO639")),
        address=_address(fake),
        phone_home=_phone(fake, "PRN"),
        phone_business=_phone(fake, "WPN"),
        email=fake.email(),
        attending_npi=fake.hl7_npi(),
        attending_name=attending,
        referring_npi=fake.hl7_npi(),
        referring_name=referring,
        admitting_npi=fake.hl7_npi(),
        admitting_name=admitting,
        patient_class=_coded(fake.hl7_patient_class()),
        admit_source=_coded(fake.hl7_admit_source()),
        discharge_disposition=_coded(fake.hl7_discharge_disposition()),
        facility_name=fake.hl7_facility_name(),
        sending_application=fake.hl7_sending_application(),
        sending_facility=fake.hl7_sending_facility(),
        receiving_application=fake.hl7_receiving_application(),
        receiving_facility=fake.hl7_sending_facility(),
        location_point_of_care=fake.random_element(["3W", "4E", "ICU", "ED", "5N"]),
        location_room=fake.hl7_room(),
        location_bed=fake.hl7_bed(),
        location_facility=fake.hl7_sending_facility(),
        admit_datetime=admit,
        discharge_datetime=discharge,
        event_datetime=discharge or admit,
        message_datetime=now,
        nk1_name=nk1,
        nk1_relationship=_coded(fake.hl7_relationship()),
        nk1_phone=_phone(fake),
        nk1_address=_address(fake),
        allergy_type=_coded(fake.hl7_allergy_type()),
        allergen=_coded(fake.hl7_allergen()),
        allergy_severity=_coded(fake.hl7_severity()),
        allergy_reaction=fake.random_element(
            ["Rash", "Anaphylaxis", "Hives", "Nausea", "Wheezing", "Itching"]
        ),
        diagnosis=_coded(fake.hl7_diagnosis()),
        diagnosis_datetime=admit,
        guarantor_name=guarantor,
        guarantor_relationship=_coded(fake.hl7_relationship()),
        guarantor_phone=_phone(fake),
        guarantor_address=_address(fake),
        guarantor_ssn=fake.ssn().replace("-", ""),
        insurance_plan_id=f"PLAN{fake.random_int(min=1000, max=9999)}",
        insurance_company_name=fake.company(),
        insurance_company_address=_address(fake),
        insurance_company_phone=_phone(fake, "WPN"),
        insurance_group_number=f"GRP{fake.random_int(min=10000, max=99999)}",
        insurance_group_name=f"{fake.company()} Group",
        insured_name=insured,
        insured_relationship=_coded(("SEL", "Self", "HL70063")),
        policy_number=f"POL{fake.random_int(min=1000000, max=9999999)}",
        placer_order_number=fake.hl7_placer_order_number(),
        filler_order_number=fake.hl7_filler_order_number(),
        observations=observations,
        birth_place=fake.city(),
        mothers_maiden=PersonName(family=fake.last_name(), given=fake.first_name_female()),
        event_occurred=admit,
        pv2_admit_reason=fake.sentence(nb_words=6),
        expected_discharge=admit + timedelta(days=3),
        visit_description=fake.sentence(nb_words=4),
    )
    return case


def case_summary(case: ClinicalCase, event: str) -> str:
    trigger = case.trigger(event)
    return f"{case.display_name()} · MRN {case.mrn} · {trigger}"


def observation_to_dict(obs: ObservationFact) -> dict[str, Any]:
    return {
        "code": obs.code,
        "name": obs.name,
        "unit": obs.unit,
        "value": obs.value,
        "ref_low": obs.ref_low,
        "ref_high": obs.ref_high,
        "flag": obs.flag.as_tuple(),
        "status": obs.status.as_tuple(),
    }

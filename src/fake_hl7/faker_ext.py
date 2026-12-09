"""Custom Faker provider for HL7-specific identifiers and coded values."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from faker.providers import BaseProvider

SEX = [
    ("F", "Female", "HL70001"),
    ("M", "Male", "HL70001"),
    ("O", "Other", "HL70001"),
    ("U", "Unknown", "HL70001"),
]

MARITAL_STATUS = [
    ("S", "Single", "HL70002"),
    ("M", "Married", "HL70002"),
    ("D", "Divorced", "HL70002"),
    ("W", "Widowed", "HL70002"),
    ("A", "Separated", "HL70002"),
]

PATIENT_CLASS = [
    ("I", "Inpatient", "HL70004"),
    ("O", "Outpatient", "HL70004"),
    ("E", "Emergency", "HL70004"),
    ("B", "Obstetrics", "HL70004"),
]

ADMIT_SOURCE = [
    ("1", "Physician referral", "HL70023"),
    ("2", "Clinic referral", "HL70023"),
    ("4", "Transfer from hospital", "HL70023"),
    ("7", "Emergency room", "HL70023"),
    ("9", "Information not available", "HL70023"),
]

DISCHARGE_DISPOSITION = [
    ("01", "Discharged to home", "HL70112"),
    ("02", "Discharged/transferred to another short-term hospital", "HL70112"),
    ("03", "Discharged/transferred to SNF", "HL70112"),
    ("07", "Left against medical advice", "HL70112"),
    ("20", "Expired", "HL70112"),
]

RELATIONSHIP = [
    ("SPO", "Spouse", "HL70063"),
    ("CHD", "Child", "HL70063"),
    ("PAR", "Parent", "HL70063"),
    ("SIB", "Sibling", "HL70063"),
    ("FND", "Friend", "HL70063"),
    ("OTH", "Other", "HL70063"),
]

ALLERGY_TYPES = [
    ("DA", "Drug allergy", "HL70127"),
    ("FA", "Food allergy", "HL70127"),
    ("MA", "Miscellaneous allergy", "HL70127"),
    ("MC", "Miscellaneous contraindication", "HL70127"),
]

ALLERGENS = [
    ("7980", "Penicillin", "RXNORM"),
    ("2670", "Codeine", "RXNORM"),
    ("1191", "Aspirin", "RXNORM"),
    ("4053", "Ibuprofen", "RXNORM"),
    ("733", "Peanut", "SCT"),
    ("256349002", "Latex", "SCT"),
]

SEVERITY = [
    ("SV", "Severe", "HL70128"),
    ("MO", "Moderate", "HL70128"),
    ("MI", "Mild", "HL70128"),
]

DIAGNOSES = [
    ("J18.9", "Pneumonia, unspecified organism", "I10"),
    ("I10", "Essential (primary) hypertension", "I10"),
    ("E11.9", "Type 2 diabetes mellitus without complications", "I10"),
    ("N39.0", "Urinary tract infection, site not specified", "I10"),
    ("J45.909", "Unspecified asthma, uncomplicated", "I10"),
    ("S72.001A", "Fracture of unspecified part of neck of right femur, initial", "I10"),
    ("I21.9", "Acute myocardial infarction, unspecified", "I10"),
    ("K80.20", "Calculus of gallbladder without cholecystitis without obstruction", "I10"),
]

RESULT_FLAGS = [
    ("N", "Normal", "HL70078"),
    ("L", "Low", "HL70078"),
    ("H", "High", "HL70078"),
    ("LL", "Critical low", "HL70078"),
    ("HH", "Critical high", "HL70078"),
]

OBSERVATION_STATUSES = [
    ("F", "Final", "HL70085"),
    ("P", "Preliminary", "HL70085"),
    ("C", "Corrected", "HL70085"),
]

LAB_PANEL = [
    ("2345-7", "Glucose", "mg/dL", 70.0, 110.0),
    ("2160-0", "Creatinine", "mg/dL", 0.6, 1.3),
    ("2823-3", "Potassium", "mmol/L", 3.5, 5.1),
    ("2951-2", "Sodium", "mmol/L", 136.0, 145.0),
    ("2075-0", "Chloride", "mmol/L", 98.0, 107.0),
    ("2028-9", "Carbon dioxide", "mmol/L", 22.0, 29.0),
    ("3094-0", "Urea nitrogen", "mg/dL", 7.0, 20.0),
]

FACILITY_NAMES = [
    "General Hospital",
    "Mercy Medical Center",
    "Riverside Community Hospital",
    "St. Mary's Health System",
    "University Medical Center",
]

SENDING_APPS = ["HIS", "ADT", "EPIC", "CERNER", "MEDITECH"]
SENDING_FACILITIES = ["MAIN", "NORTH", "SOUTH", "EAST", "WEST"]
RECEIVING_APPS = ["LAB", "RIS", "PACS", "PHARM", "BILLING"]


class Hl7Provider(BaseProvider):
    """Faker provider for HL7 identifiers, timestamps, and coded vocabularies."""

    def hl7_mrn(self) -> str:
        return str(self.generator.random_int(min=100000, max=9999999))

    def hl7_message_control_id(self) -> str:
        stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        suffix = self.generator.random_int(min=1000, max=9999)
        return f"MSG{stamp}{suffix}"

    def hl7_placer_order_number(self) -> str:
        return f"ORD{self.generator.random_int(min=100000, max=999999)}"

    def hl7_filler_order_number(self) -> str:
        return f"FIL{self.generator.random_int(min=100000, max=999999)}"

    def hl7_account_number(self) -> str:
        return f"ACC{self.generator.random_int(min=1000000, max=9999999)}"

    def hl7_visit_number(self) -> str:
        return f"VIS{self.generator.random_int(min=100000, max=999999)}"

    def hl7_npi(self) -> str:
        return "".join(str(self.generator.random_int(min=0, max=9)) for _ in range(10))

    def hl7_timestamp(self, when: datetime | None = None) -> str:
        value = when or datetime.now(UTC)
        return value.strftime("%Y%m%d%H%M%S")

    def hl7_date(self, when: datetime | None = None) -> str:
        value = when or self.generator.date_of_birth(minimum_age=1, maximum_age=95)
        if isinstance(value, datetime):
            return value.strftime("%Y%m%d")
        return value.strftime("%Y%m%d")

    def hl7_coded(self, choices: list[tuple[str, str, str]]) -> tuple[str, str, str]:
        return self.random_element(choices)

    def hl7_sex(self) -> tuple[str, str, str]:
        return self.hl7_coded(SEX)

    def hl7_marital_status(self) -> tuple[str, str, str]:
        return self.hl7_coded(MARITAL_STATUS)

    def hl7_patient_class(self) -> tuple[str, str, str]:
        return self.hl7_coded(PATIENT_CLASS)

    def hl7_admit_source(self) -> tuple[str, str, str]:
        return self.hl7_coded(ADMIT_SOURCE)

    def hl7_discharge_disposition(self) -> tuple[str, str, str]:
        return self.hl7_coded(DISCHARGE_DISPOSITION)

    def hl7_relationship(self) -> tuple[str, str, str]:
        return self.hl7_coded(RELATIONSHIP)

    def hl7_allergy_type(self) -> tuple[str, str, str]:
        return self.hl7_coded(ALLERGY_TYPES)

    def hl7_allergen(self) -> tuple[str, str, str]:
        return self.hl7_coded(ALLERGENS)

    def hl7_severity(self) -> tuple[str, str, str]:
        return self.hl7_coded(SEVERITY)

    def hl7_diagnosis(self) -> tuple[str, str, str]:
        return self.hl7_coded(DIAGNOSES)

    def hl7_result_flag(self) -> tuple[str, str, str]:
        return self.hl7_coded(RESULT_FLAGS)

    def hl7_observation_status(self) -> tuple[str, str, str]:
        return self.hl7_coded(OBSERVATION_STATUSES)

    def hl7_facility_name(self) -> str:
        return self.random_element(FACILITY_NAMES)

    def hl7_sending_application(self) -> str:
        return self.random_element(SENDING_APPS)

    def hl7_sending_facility(self) -> str:
        return self.random_element(SENDING_FACILITIES)

    def hl7_receiving_application(self) -> str:
        return self.random_element(RECEIVING_APPS)

    def hl7_room(self) -> str:
        return f"{self.generator.random_int(min=100, max=999)}"

    def hl7_bed(self) -> str:
        return self.random_element(["A", "B", "C", "D"])

    def hl7_lab_panel(self) -> list[dict[str, Any]]:
        """Build a small chemistry panel with values near reference ranges."""
        rows: list[dict[str, Any]] = []
        for code, name, unit, low, high in LAB_PANEL:
            # Bias toward in-range values with occasional outliers.
            if self.generator.random_int(min=1, max=10) <= 8:
                value = round(self.generator.pyfloat(min_value=low, max_value=high), 2)
                flag = ("N", "Normal", "HL70078")
            elif self.generator.boolean():
                value = round(self.generator.pyfloat(min_value=low * 0.5, max_value=low), 2)
                flag = ("L", "Low", "HL70078")
            else:
                value = round(self.generator.pyfloat(min_value=high, max_value=high * 1.5), 2)
                flag = ("H", "High", "HL70078")
            rows.append(
                {
                    "code": code,
                    "name": name,
                    "unit": unit,
                    "value": value,
                    "ref_low": low,
                    "ref_high": high,
                    "flag": flag,
                    "status": self.hl7_observation_status(),
                }
            )
        return rows

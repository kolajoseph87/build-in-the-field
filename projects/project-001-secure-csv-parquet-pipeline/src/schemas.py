from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class HospitalVisit:
    patient_id: str
    visit_date: date
    total_cost: Decimal
    facility_id: str
    record_owner: str

    def as_parquet_row(self) -> dict[str, object]:
        return {
            "patient_id": self.patient_id,
            "visit_date": self.visit_date,
            "total_cost": self.total_cost,
            "facility_id": self.facility_id,
            "record_owner": self.record_owner,
            "year": self.visit_date.year,
            "month": self.visit_date.month,
            "day": self.visit_date.day,
        }

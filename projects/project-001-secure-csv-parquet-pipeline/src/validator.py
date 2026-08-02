from datetime import date
from decimal import Decimal, InvalidOperation

from .schemas import HospitalVisit

REQUIRED_FIELDS = (
    "patient_id",
    "visit_date",
    "total_cost",
    "facility_id",
    "record_owner",
)


def validate_schema(headers: list[str]) -> None:
    expected = set(REQUIRED_FIELDS)
    actual = set(headers)
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    if missing or unexpected:
        details = []
        if missing:
            details.append(f"missing required columns: {', '.join(missing)}")
        if unexpected:
            details.append(f"unexpected columns: {', '.join(unexpected)}")
        raise RowValidationError("INVALID_SCHEMA", "header", "; ".join(details))


class RowValidationError(ValueError):
    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field


def validate_row(row: dict[str, str], max_field_length: int) -> HospitalVisit:
    for field in REQUIRED_FIELDS:
        value = row.get(field, "")
        if not value.strip():
            raise RowValidationError("MISSING_REQUIRED_VALUE", field, f"{field} is required")
        if len(value) > max_field_length:
            raise RowValidationError("FIELD_TOO_LONG", field, f"{field} exceeds the length limit")

    try:
        visit_date = date.fromisoformat(row["visit_date"].strip())
    except ValueError as exc:
        raise RowValidationError("INVALID_DATE", "visit_date", "visit_date must use YYYY-MM-DD") from exc

    try:
        total_cost = Decimal(row["total_cost"].strip())
    except InvalidOperation as exc:
        raise RowValidationError("INVALID_NUMBER", "total_cost", "total_cost must be a number") from exc
    if not total_cost.is_finite() or total_cost < 0:
        raise RowValidationError("INVALID_COST", "total_cost", "total_cost must be finite and non-negative")

    return HospitalVisit(
        patient_id=row["patient_id"].strip(),
        visit_date=visit_date,
        total_cost=total_cost,
        facility_id=row["facility_id"].strip(),
        record_owner=row["record_owner"].strip().lower(),
    )

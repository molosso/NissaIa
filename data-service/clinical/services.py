from collections import Counter
from datetime import date, datetime
from statistics import mean


def compute_bmi(weight_kg: float | None, height_cm: float | None) -> float | None:
    if not weight_kg or not height_cm:
        return None
    height_m = height_cm / 100
    if height_m <= 0:
        return None
    return round(weight_kg / (height_m * height_m), 2)


def compute_age(date_of_birth: date | None) -> int | None:
    if not date_of_birth:
        return None
    today = date.today()
    age = today.year - date_of_birth.year
    if (today.month, today.day) < (date_of_birth.month, date_of_birth.day):
        age -= 1
    return age


def build_record_number(patient_id: str, birth_year: int) -> str:
    return f"DOS-{birth_year}-{patient_id[-6:].upper()}"


def mean_or_zero(values: list[float]) -> float:
    return round(mean(values), 2) if values else 0.0


def bmi_bucket(bmi: float | None) -> str:
    if bmi is None:
        return "unknown"
    if bmi < 18.5:
        return "underweight"
    if bmi < 25:
        return "normal"
    if bmi < 30:
        return "overweight"
    return "obese"


def age_bucket(age: int | None) -> str:
    if age is None:
        return "Inconnu"
    if age < 20:
        return "<20"
    if age < 25:
        return "20-24"
    if age < 30:
        return "25-29"
    if age < 35:
        return "30-34"
    if age < 40:
        return "35-39"
    return "40+"


def month_key(moment: datetime) -> str:
    return moment.strftime("%Y-%m")


def month_label(key: str) -> str:
    year, month = key.split("-")
    names = {
        "01": "Jan",
        "02": "Fev",
        "03": "Mar",
        "04": "Avr",
        "05": "Mai",
        "06": "Jun",
        "07": "Jul",
        "08": "Aou",
        "09": "Sep",
        "10": "Oct",
        "11": "Nov",
        "12": "Dec",
    }
    return f"{names.get(month, month)} {year}"


def top_counter_payload(counter: Counter, limit: int = 6) -> list[dict]:
    return [{"label": label, "value": value} for label, value in counter.most_common(limit)]

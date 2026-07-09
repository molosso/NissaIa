from datetime import date


def to_float(value):
    if value in (None, "", "null"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_bool(value):
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"oui", "yes", "true", "1"}


def compute_age(date_of_birth: str | None) -> int | None:
    if not date_of_birth or len(str(date_of_birth)) < 4:
        return None
    try:
        year, month, day = [int(part) for part in str(date_of_birth)[:10].split("-")]
        birth = date(year, month, day)
    except (TypeError, ValueError):
        return None
    today = date.today()
    age = today.year - birth.year
    if (today.month, today.day) < (birth.month, birth.day):
        age -= 1
    return max(age, 0)


def preprocess_features(raw_features: dict, patient_profile: dict | None = None) -> dict:
    # Keep raw categorical values when needed, but normalize every numeric-like
    # value to float so downstream services do not have to repeat this logic.
    patient_profile = patient_profile or {}
    features = {}
    for key, value in raw_features.items():
        numeric_value = to_float(value)
        features[key] = numeric_value if numeric_value is not None else value

    weight = to_float(raw_features.get("weight_kg"))
    height = to_float(raw_features.get("height_cm"))
    lh = to_float(raw_features.get("lh"))
    fsh = to_float(raw_features.get("fsh"))
    glucose = to_float(raw_features.get("glucose", raw_features.get("rbs")))
    insulin = to_float(raw_features.get("insulin"))
    left_follicles = to_float(raw_features.get("follicle_left"))
    right_follicles = to_float(raw_features.get("follicle_right"))

    # Derived biomarkers are created here once so the model and the
    # recommendation service both work from the same normalized inputs.
    if weight is not None and height is not None and height > 0 and not features.get("bmi"):
        height_m = height / 100
        features["bmi"] = round(weight / (height_m * height_m), 2)

    if lh is not None and fsh is not None and fsh > 0:
        features["lh_fsh_ratio"] = round(lh / fsh, 2)
        features["Ratio_LH_FSH"] = features["lh_fsh_ratio"]

    if fsh is not None and lh is not None and lh > 0:
        features["fsh_lh_ratio"] = round(fsh / lh, 2)
        features["FSH_LH"] = features["fsh_lh_ratio"]

    if glucose is not None and insulin is not None and not features.get("homa_ir"):
        features["homa_ir"] = round((glucose * insulin) / 405, 2)

    if features.get("follicle_count") is None and left_follicles is not None and right_follicles is not None:
        features["follicle_count"] = round(left_follicles + right_follicles, 2)

    if "dhea" in features and features.get("dheas") is None:
        features["dheas"] = features["dhea"]
    if "dheas" in features and features.get("dhea") is None:
        features["dhea"] = features["dheas"]

    features["glucose"] = glucose
    features["rbs"] = glucose
    features["weight_gain"] = to_bool(raw_features.get("weight_gain"))
    features["hair_growth"] = to_bool(raw_features.get("hair_growth"))
    features["skin_darkening"] = to_bool(raw_features.get("skin_darkening"))
    features["pimples"] = to_bool(raw_features.get("pimples"))
    features["hair_loss"] = to_bool(raw_features.get("hair_loss"))
    features["cycle_irregular"] = to_bool(raw_features.get("cycle_irregular"))
    features["ultrasound_available"] = to_bool(raw_features.get("ultrasound_available"))
    features["ultrasound_summary"] = str(raw_features.get("ultrasound_summary") or "").strip() or None
    features["medical_comment"] = str(raw_features.get("medical_comment") or "").strip() or None
    features["ovulation_status"] = str(raw_features.get("ovulation_status") or "").strip().lower() or None

    if features.get("age") is None:
        profile_age = to_float(patient_profile.get("age"))
        features["age"] = int(profile_age) if profile_age is not None else compute_age(patient_profile.get("date_of_birth"))

    if features.get("children_count") is None:
        children_count = to_float(patient_profile.get("children_count"))
        features["children_count"] = int(children_count) if children_count is not None else 0

    features["wants_pregnancy"] = str(patient_profile.get("wants_pregnancy") or "").strip().lower() or None
    features["infertility_history"] = str(patient_profile.get("infertility_history") or "").strip().lower() or None
    features["irregular_cycles"] = str(patient_profile.get("irregular_cycles") or "").strip().lower() or None
    if features.get("cycle_irregular") is False and to_bool(patient_profile.get("irregular_cycles")):
        features["cycle_irregular"] = True
    features["Ratio_LH_FSH"] = features.get("lh_fsh_ratio")
    features["Follicle_Total"] = features.get("follicle_count")


    return features

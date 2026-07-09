def normalize_text(values: list[str]) -> set[str]:
    return {value.strip().lower() for value in values if value and value.strip()}


def yes_value(value) -> bool:
    return str(value or "").strip().lower() in {"oui", "yes", "true", "1"}


def extract_symptoms(patient_profile: dict, symptoms: list[str]) -> set[str]:
    # Symptoms can come from structured frontend fields or free-text notes.
    # We normalize them once so the rule engine stays deterministic.
    collected = set(normalize_text(symptoms))
    for field_name in ("consultation_reason", "antecedents", "notes", "prior_fertility_treatments"):
        raw_value = patient_profile.get(field_name)
        if raw_value:
            collected.update(normalize_text(str(raw_value).replace(",", " ").split()))
    return collected


def infer_age(patient_profile: dict) -> int | None:
    explicit_age = patient_profile.get("age")
    if isinstance(explicit_age, (int, float)):
        return int(explicit_age)
    date_of_birth = patient_profile.get("date_of_birth")
    if isinstance(date_of_birth, str) and len(date_of_birth) >= 4 and date_of_birth[:4].isdigit():
        return max(0, 2026 - int(date_of_birth[:4]))
    return None


def append_unique(recommendations: list[dict], item: dict) -> None:
    key = (item["category"], item["title"])
    if any((existing["category"], existing["title"]) == key for existing in recommendations):
        return
    recommendations.append(item)


def build_treatment_recommendations(
    *,
    diagnosis: str,
    risk_level: str,
    probability: float | None,
    engineered_features: dict,
    patient_profile: dict,
    symptoms: list[str],
) -> list[dict]:
    # The recommendation service is intentionally rule-based. In a medical
    # product this makes the logic easier to justify, test, and adapt locally.
    recommendations: list[dict] = []
    normalized_symptoms = extract_symptoms(patient_profile, symptoms)

    bmi = engineered_features.get("bmi") or patient_profile.get("bmi")
    homa_ir = engineered_features.get("homa_ir")
    cycle_status = str(engineered_features.get("cycle_status") or "").lower()
    ovulation_status = str(engineered_features.get("ovulation_status") or "").lower()
    glucose = engineered_features.get("glucose")
    hba1c = engineered_features.get("hba1c")
    cholesterol = engineered_features.get("cholesterol")
    triglycerides = engineered_features.get("triglycerides")
    ldl = engineered_features.get("ldl")
    hdl = engineered_features.get("hdl")
    follicle_count = engineered_features.get("follicle_count")
    lh_fsh_ratio = engineered_features.get("lh_fsh_ratio")
    amh = engineered_features.get("amh")
    testosterone = engineered_features.get("testosterone")
    dheas = engineered_features.get("dheas") or engineered_features.get("dhea")
    prolactin = engineered_features.get("prolactin")
    ultrasound_available = bool(engineered_features.get("ultrasound_available"))
    ultrasound_summary = str(engineered_features.get("ultrasound_summary") or "").lower()
    medical_comment = str(engineered_features.get("medical_comment") or "").lower()

    wants_pregnancy = yes_value(patient_profile.get("wants_pregnancy"))
    infertility_history = yes_value(patient_profile.get("infertility_history"))
    miscarriage_history = yes_value(patient_profile.get("miscarriage_history"))
    irregular_cycles = yes_value(patient_profile.get("irregular_cycles"))
    on_treatment = yes_value(patient_profile.get("on_treatment"))
    children_count = int(patient_profile.get("children_count") or 0)
    region = str(patient_profile.get("region") or patient_profile.get("city") or "").strip()
    age = infer_age(patient_profile)

    if diagnosis == "pcos" or risk_level in {"high", "moderate"}:
        append_unique(
            recommendations,
            {
                "category": "follow_up",
                "title": "Confirmer et cadrer la prise en charge specialisee",
                "details": "Programmer un suivi gynecologique et endocrinologique pour confirmer le SOPK, prioriser le bilan hormonal et organiser un controle clinique rapproche.",
                "priority": "high" if risk_level == "high" else "medium",
            },
        )

    if bmi and bmi >= 25:
        append_unique(
            recommendations,
            {
                "category": "lifestyle",
                "title": "Mettre en place une strategie hygieno-dietetique",
                "details": "Encourager une perte ponderale progressive, la reduction des boissons sucrees et du pain raffine, et un suivi nutritionnel adapte au mode de vie de la patiente.",
                "priority": "high" if bmi >= 30 else "medium",
            },
        )

    if bmi and bmi >= 30:
        append_unique(
            recommendations,
            {
                "category": "physical_activity",
                "title": "Structurer l'activite physique hebdomadaire",
                "details": "Viser au moins 150 minutes d'activite physique par semaine avec marche rapide, velo d'appartement ou exercices a domicile selon les possibilites locales.",
                "priority": "medium",
            },
        )

    if homa_ir and homa_ir >= 2.5:
        append_unique(
            recommendations,
            {
                "category": "metabolic",
                "title": "Surveiller la resistance a l'insuline",
                "details": "Completer le bilan metabolique et discuter d'une prise en charge de type metformine si la resistance a l'insuline se confirme apres evaluation clinique.",
                "priority": "high",
            },
        )

    if wants_pregnancy or "grossesse" in normalized_symptoms or "ovulation" in normalized_symptoms:
        append_unique(
            recommendations,
            {
                "category": "fertility",
                "title": "Orienter le suivi fertilite",
                "details": "Si le desir de grossesse est present, suivre l'ovulation, optimiser le poids et orienter vers une consultation de fertilite ou PMA si besoin.",
                "priority": "high" if infertility_history else "medium",
            },
        )

    if infertility_history or "infertilite" in normalized_symptoms or "fertility" in normalized_symptoms:
        append_unique(
            recommendations,
            {
                "category": "fertility",
                "title": "Documenter le parcours d'infertilite",
                "details": "Rassembler les bilans precedents, la duree d'infertilite et les traitements deja essayes afin d'orienter plus vite la prise en charge specialisee.",
                "priority": "high" if wants_pregnancy else "medium",
            },
        )

    if miscarriage_history:
        append_unique(
            recommendations,
            {
                "category": "fertility",
                "title": "Surveiller les antecedents de fausses couches",
                "details": "Prevoir un suivi precoce en cas de grossesse et rechercher les facteurs endocriniens ou metaboliques associes si les fausses couches se repetent.",
                "priority": "medium",
            },
        )

    if children_count == 0 and wants_pregnancy:
        append_unique(
            recommendations,
            {
                "category": "conception",
                "title": "Structurer un parcours conception",
                "details": "Conseiller un suivi des cycles, une fenetre ovulatoire et une evaluation preconceptionnelle avant d'envisager une orientation PMA.",
                "priority": "medium",
            },
        )

    if irregular_cycles or "amenorrhee" in normalized_symptoms or "oligomenorrhee" in normalized_symptoms or "oligomenorrhee" in cycle_status:
        append_unique(
            recommendations,
            {
                "category": "cycle",
                "title": "Regulariser et surveiller le cycle",
                "details": "Prevoir un suivi du cycle et discuter d'une strategie de regulation hormonale selon les contre-indications et objectifs de la patiente.",
                "priority": "medium",
            },
        )

    if (lh_fsh_ratio is not None and lh_fsh_ratio >= 2) or (amh is not None and amh >= 4.5):
        append_unique(
            recommendations,
            {
                "category": "gynecology",
                "title": "Croiser les marqueurs typiques du SOPK",
                "details": "Un rapport LH/FSH eleve ou une AMH augmentee renforcent la suspicion clinique et justifient une interpretation gynecologique complete.",
                "priority": "medium",
            },
        )

    if (testosterone is not None and testosterone >= 55) or (dheas is not None and dheas >= 250) or "hirsutisme" in normalized_symptoms:
        append_unique(
            recommendations,
            {
                "category": "hyperandrogenism",
                "title": "Prendre en charge l'hyperandrogenie clinique",
                "details": "Evaluer les options de prise en charge du hirsutisme et des signes d'hyperandrogenie avec un suivi dermatologique ou gynecologique si besoin.",
                "priority": "medium",
            },
        )

    if prolactin is not None and prolactin >= 25:
        append_unique(
            recommendations,
            {
                "category": "endocrinology",
                "title": "Verifier l'hyperprolactinemie",
                "details": "Recontroler la prolactine a distance du stress et des variations de cycle, puis discuter une evaluation endocrinologique si l'anomalie persiste.",
                "priority": "medium",
            },
        )

    if glucose is not None and glucose >= 100:
        append_unique(
            recommendations,
            {
                "category": "glycemia",
                "title": "Renforcer la surveillance glycemique",
                "details": "Mettre en place un suivi de la glycemie a jeun et discuter d'examens complementaires si l'anomalie persiste.",
                "priority": "medium" if glucose < 126 else "high",
            },
        )

    if hba1c is not None and hba1c >= 5.7:
        append_unique(
            recommendations,
            {
                "category": "glycemia",
                "title": "Interpreter l'HbA1c dans le risque metabolique",
                "details": "Une HbA1c elevee justifie un renforcement du suivi metabolique et des conseils nutritionnels avec reduction des sucres rapides.",
                "priority": "medium" if hba1c < 6.5 else "high",
            },
        )

    if homa_ir and homa_ir >= 3:
        append_unique(
            recommendations,
            {
                "category": "nutrition",
                "title": "Renforcer les conseils alimentaires anti-insulinoresistance",
                "details": "Fractionner les glucides, privilegier legumes secs, semoule complete, proteines maigres et limiter sodas, viennoiseries et fritures frequentes.",
                "priority": "high",
            },
        )

    if cycle_status and cycle_status not in {"", "- selectionner -", "regular", "reguliers (21-35j)"}:
        append_unique(
            recommendations,
            {
                "category": "monitoring",
                "title": "Suivre l'evolution des symptomes gynecologiques",
                "details": "Documenter les cycles, le poids, les symptomes cutanes et les examens biologiques lors des consultations de suivi.",
                "priority": "medium",
            },
        )

    if ovulation_status in {"absente", "anovulation", "non"}:
        append_unique(
            recommendations,
            {
                "category": "fertility",
                "title": "Documenter l'absence d'ovulation",
                "details": "Associer le suivi de l'ovulation aux donnees biologiques et envisager une orientation gyneco-fertilite si le projet de grossesse est actif.",
                "priority": "high" if wants_pregnancy else "medium",
            },
        )

    if cholesterol is not None and cholesterol >= 200:
        append_unique(
            recommendations,
            {
                "category": "lipids",
                "title": "Surveiller le profil lipidique",
                "details": "Completer le bilan lipidique et renforcer les conseils hygieno-dietetiques avec diminution des fritures, viennoiseries et produits ultra-transformes.",
                "priority": "medium",
            },
        )

    if triglycerides is not None and triglycerides >= 150:
        append_unique(
            recommendations,
            {
                "category": "lipids",
                "title": "Corriger l'hypertriglyceridemie",
                "details": "Reevaluer l'alimentation, l'activite physique et le contexte metabolique si les triglycerides restent eleves.",
                "priority": "medium",
            },
        )

    if ldl is not None and ldl >= 130:
        append_unique(
            recommendations,
            {
                "category": "lipids",
                "title": "Cibler la baisse du LDL",
                "details": "Reduire les graisses saturees et planifier un controle lipidique de suivi si le LDL reste eleve.",
                "priority": "medium",
            },
        )

    if hdl is not None and hdl < 50:
        append_unique(
            recommendations,
            {
                "category": "physical_activity",
                "title": "Ameliorer le profil HDL",
                "details": "L'activite physique reguliere et la perte de poids peuvent aider a ameliorer un HDL bas dans un contexte de SOPK.",
                "priority": "low",
            },
        )

    if "acne" in normalized_symptoms:
        append_unique(
            recommendations,
            {
                "category": "dermatology",
                "title": "Prevoir une prise en charge dermatologique si necessaire",
                "details": "Surveiller l'acne et discuter d'une orientation dermatologique en cas d'impact fonctionnel ou psychologique important.",
                "priority": "low",
            },
        )

    if follicle_count is not None and follicle_count >= 12:
        append_unique(
            recommendations,
            {
                "category": "gynecology",
                "title": "Croiser les donnees biologiques et ovariennes",
                "details": "Un nombre eleve de follicules renforce l'interet d'une interpretation gynecologique complete, surtout si les cycles sont perturbes.",
                "priority": "medium",
            },
        )

    if ultrasound_available:
        append_unique(
            recommendations,
            {
                "category": "imaging",
                "title": "Interpreter l'imagerie ovarienne avec le bilan clinique",
                "details": "Relire l'echographie ovarienne avec le bilan hormonal pour rechercher un aspect multifolliculaire ou polykystique concordant.",
                "priority": "medium",
            },
        )

    if "polykyst" in ultrasound_summary or "multifollic" in ultrasound_summary or "polykyst" in medical_comment:
        append_unique(
            recommendations,
            {
                "category": "suspicion",
                "title": "Suspicion SOPK renforcee par l'imagerie ou le commentaire clinique",
                "details": "La concordance entre l'imagerie, les marqueurs biologiques et les troubles ovulatoires renforce l'hypothese de SOPK.",
                "priority": "high",
            },
        )

    if on_treatment:
        append_unique(
            recommendations,
            {
                "category": "monitoring",
                "title": "Reevaluer l'efficacite du traitement en cours",
                "details": "Comparer les symptomes, le poids, les cycles et les biomarqueurs pour verifier la reponse au traitement deja instaure.",
                "priority": "medium",
            },
        )

    if region:
        append_unique(
            recommendations,
            {
                "category": "local_care",
                "title": "Adapter le suivi au contexte algerien",
                "details": f"Orienter si besoin vers une gynecologue, endocrinologue ou nutritionniste disponible dans la wilaya de {region} ou la ville la plus proche.",
                "priority": "low",
            },
        )

    if age is not None and age >= 35 and wants_pregnancy:
        append_unique(
            recommendations,
            {
                "category": "fertility",
                "title": "Accroitre la vigilance fertilite apres 35 ans",
                "details": "Associer le desir de grossesse et l'age maternel a une orientation plus precoce si la conception tarde.",
                "priority": "high" if infertility_history else "medium",
            },
        )

    if wants_pregnancy and infertility_history and age is not None and age >= 30:
        append_unique(
            recommendations,
            {
                "category": "pma",
                "title": "Discuter une orientation PMA si le delai de conception se prolonge",
                "details": "En cas d'infertilite documentee et de desir de grossesse, une orientation plus precoce vers un parcours PMA peut etre pertinente.",
                "priority": "high",
            },
        )

    if probability is not None and probability < 0.4:
        append_unique(
            recommendations,
            {
                "category": "reassessment",
                "title": "Reevaluer si les symptomes persistent",
                "details": "Une probabilite faible n'exclut pas un suivi. Reprendre le bilan si la symptomatologie evolue ou se renforce.",
                "priority": "low",
            },
        )

    if not recommendations:
        append_unique(
            recommendations,
            {
                "category": "follow_up",
                "title": "Maintenir un suivi clinique simple",
                "details": "Aucune alerte therapeutique majeure n'est ressortie. Garder un suivi clinique et biologique si les symptomes persistent.",
                "priority": "low",
            },
        )

    return recommendations

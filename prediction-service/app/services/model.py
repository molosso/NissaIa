from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger("prediction-service.model")

MODEL_VERSION = "stacking-final-features-sopk-v2"
MODEL_DIR = Path(__file__).resolve().parents[2] / "models"

MODEL_COLUMNS = [
    "Age (yrs)", "Weight (Kg)", "Height(Cm)", "BMI", "Blood Group",
    "Pulse rate(bpm)", "RR (breaths/min)", "Hb(g/dl)", "Cycle(R/I)",
    "Cycle length(days)", "Marraige Status (Yrs)", "Pregnant(Y/N)",
    "No. of aborptions", "I beta-HCG(mIU/mL)", "II beta-HCG(mIU/mL)",
    "FSH(mIU/mL)", "LH(mIU/mL)", "FSH/LH", "Hip(inch)", "Waist(inch)",
    "Waist:Hip Ratio", "TSH (mIU/L)", "AMH(ng/mL)", "PRL(ng/mL)",
    "Vit D3 (ng/mL)", "PRG(ng/mL)", "RBS(mg/dl)", "Weight gain(Y/N)",
    "hair growth(Y/N)", "Skin darkening (Y/N)", "Hair loss(Y/N)",
    "Pimples(Y/N)", "Fast food (Y/N)", "Reg.Exercise(Y/N)",
    "BP _Systolic (mmHg)", "BP _Diastolic (mmHg)", "Follicle No. (L)",
    "Follicle No. (R)", "Avg. F size (L) (mm)", "Avg. F size (R) (mm)",
    "Endometrium (mm)", "Ratio_LH_FSH", "Follicle_Total",
]

MEDICAL_FEATURES = [
    "amh", "fsh", "lh", "fsh_lh_ratio", "lh_fsh_ratio", "prolactin",
    "glucose", "weight_gain", "hair_growth", "skin_darkening",
    "pimples", "hair_loss", "cycle_irregular", "age"
]


class ModelBundle:
    def __init__(self) -> None:
        self.model_path = MODEL_DIR / "model.pkl"
        self.imputer_path = MODEL_DIR / "imputer.pkl"
        self.scaler_path = MODEL_DIR / "scaler.pkl"
        self.final_features_path = MODEL_DIR / "final_features.pkl"
        
        logger.info(
            "loading_pkl_bundle model_path=%s imputer_path=%s scaler_path=%s final_features_path=%s",
            self.model_path, self.imputer_path, self.scaler_path, self.final_features_path,
        )
        self.model = joblib.load(self.model_path)
        self.imputer = joblib.load(self.imputer_path)
        self.scaler = joblib.load(self.scaler_path)
        self.final_features = list(joblib.load(self.final_features_path))
        
        logger.info(
            "model_loaded_successfully model=%s expected_columns=%s final_features=%s",
            type(self.model).__name__, len(MODEL_COLUMNS), self.final_features,
        )


bundle = ModelBundle()


def _float(value: Any) -> float | None:
    if value in (None, "", "null"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _binary(value: Any) -> float | None:
    if value in (None, "", "null"):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return 1.0 if str(value).strip().lower() in {"oui", "yes", "true", "1", "irregular", "irregulier"} else 0.0


def build_model_frame(features: dict) -> pd.DataFrame:
    row = {column: np.nan for column in MODEL_COLUMNS}

    fsh = _float(features.get("fsh"))
    lh  = _float(features.get("lh"))
    follicle_count = _float(features.get("follicle_count"))
    ratio_lh_fsh   = _float(features.get("lh_fsh_ratio"))
    ratio_fsh_lh   = _float(features.get("fsh_lh_ratio"))

    row["Age (yrs)"]            = _float(features.get("age"))
    row["FSH(mIU/mL)"]          = fsh
    row["LH(mIU/mL)"]           = lh
    row["FSH/LH"]               = ratio_fsh_lh if ratio_fsh_lh is not None else (round(fsh / lh, 4) if fsh and lh and lh > 0 else np.nan)
    row["Ratio_LH_FSH"]         = ratio_lh_fsh if ratio_lh_fsh is not None else (round(lh / fsh, 4) if lh and fsh and fsh > 0 else np.nan)
    row["AMH(ng/mL)"]           = _float(features.get("amh"))
    row["PRL(ng/mL)"]           = _float(features.get("prolactin"))
    row["RBS(mg/dl)"]           = _float(features.get("glucose", features.get("rbs")))
    row["Follicle_Total"]       = follicle_count
    row["Weight gain(Y/N)"]     = _binary(features.get("weight_gain"))
    row["hair growth(Y/N)"]     = _binary(features.get("hair_growth"))
    row["Skin darkening (Y/N)"] = _binary(features.get("skin_darkening"))
    row["Pimples(Y/N)"]         = _binary(features.get("pimples"))
    row["Hair loss(Y/N)"]       = _binary(features.get("hair_loss"))
    row["Cycle(R/I)"]           = _binary(features.get("cycle_irregular"))

    if follicle_count is not None:
        row["Follicle No. (L)"] = round(follicle_count / 2, 2)
        row["Follicle No. (R)"] = round(follicle_count / 2, 2)

    return pd.DataFrame([row], columns=MODEL_COLUMNS)


def selected_feature_names() -> list[str]:
    return bundle.final_features


def transform_for_model(features: dict):
    frame = build_model_frame(features)
    imputed = bundle.imputer.transform(frame)
    scaled  = bundle.scaler.transform(pd.DataFrame(imputed, columns=MODEL_COLUMNS))
    scaled_frame = pd.DataFrame(scaled, columns=MODEL_COLUMNS)
    selected = scaled_frame[bundle.final_features]
    return frame, selected


# =====================================================================
# RÈGLES CLINIQUES LISSÉES — Complément de cohérence médicale
# Évite les variations brusques. Utilise des bonus cumulatifs discrets
# et applique des barrières strictes par niveau de risque.
# =====================================================================
def apply_clinical_rules(features: dict, probability: float) -> dict:
    alerts = []
    boosted = probability

    lh = _float(features.get("lh"))
    fsh = _float(features.get("fsh"))
    amh = _float(features.get("amh"))
    prl = _float(features.get("prolactin"))
    age = _float(features.get("age"))
    
    # Recalcul du ratio si manquant
    ratio = _float(features.get("lh_fsh_ratio"))
    if ratio is None and lh and fsh and fsh > 0:
        ratio = round(lh / fsh, 2)

    total_boost = 0.0

    # 1. Ratio LH/FSH (Inversion hormonale)
    if ratio is not None:
        if ratio >= 3.0:
            alerts.append({
                "feature": "Ratio LH/FSH",
                "value": ratio,
                "severity": "high",
                "message": f"Ratio LH/FSH très élevé ({ratio:.2f} ≥ 3) — Forte suspicion d'anovulation d'origine neuro-endocrine."
            })
            total_boost += 0.15
        elif ratio >= 2.0:
            alerts.append({
                "feature": "Ratio LH/FSH",
                "value": ratio,
                "severity": "medium",
                "message": f"Ratio LH/FSH inversé ({ratio:.2f} ≥ 2) — Évocateur d'un profil neuro-hormonal SOPK."
            })
            total_boost += 0.08

    # 2. LH Absolue (Hyperpulsatilité GnRH)
    if lh is not None:
        if lh > 15.0:
            alerts.append({
                "feature": "LH",
                "value": lh,
                "severity": "high",
                "message": f"Taux de LH très élevé ({lh:.1f} mIU/mL) hors pic — Évocateur de dystrophie ovarienne."
            })
            total_boost += 0.12
        elif lh > 10.0:
            alerts.append({
                "feature": "LH",
                "value": lh,
                "severity": "medium",
                "message": f"Taux de LH modérément élevé ({lh:.1f} mIU/mL)."
            })
            total_boost += 0.05

    # 3. Profil combiné LH élevé / FSH bas
    if lh is not None and fsh is not None and fsh < 5.0 and lh > 8.0:
        alerts.append({
            "feature": "LH / FSH",
            "value": None,
            "severity": "high",
            "message": f"Profil combiné LH élevé ({lh:.1f}) et FSH bas ({fsh:.1f}) — Déséquilibre gonadotrope classique."
        })
        total_boost += 0.10

    # 4. AMH (Seuils physiologiques corrélés à l'âge)
    if amh is not None:
        is_older_patient = age is not None and age > 35
        high_amh_threshold = 5.0 if is_older_patient else 6.0
        med_amh_threshold = 3.0 if is_older_patient else 3.5

        if amh > high_amh_threshold:
            alerts.append({
                "feature": "AMH",
                "value": amh,
                "severity": "high",
                "message": f"AMH très élevée ({amh:.1f} ng/mL) — Évocatrice d'une prolifération microfolliculaire."
            })
            total_boost += 0.15
        elif amh > med_amh_threshold:
            alerts.append({
                "feature": "AMH",
                "value": amh,
                "severity": "medium",
                "message": f"AMH modérément élevée ({amh:.1f} ng/mL) — Réserve ovarienne excessive."
            })
            total_boost += 0.07

    # Application de l'incrément
    boosted += total_boost

    # 5. Prolactine (Diagnostic différentiel — Effet stabilisateur)
    if prl is not None and prl > 25.0:
        alerts.append({
            "feature": "Prolactine",
            "value": prl,
            "severity": "medium",
            "message": f"Hyperprolactinémie biologique ({prl:.1f} ng/mL) — Diagnostic différentiel à écarter cliniquement."
        })
        if len(alerts) == 1: 
            boosted -= 0.05

    # =====================================================================
    # HARMONISATION STRATE DE RISQUE (Plafonnement intelligent)
    # Paliers de risque définis : Faible < 42% | Moyen [42% - 72%[ | Élevé ≥ 72%
    # =====================================================================
    has_high_severity = any(a["severity"] == "high" for a in alerts)
    has_med_severity = any(a["severity"] == "medium" for a in alerts)

    if has_high_severity:
        # Sécurise une transition douce vers la zone haute
        boosted = max(boosted, 0.75) 
    elif has_med_severity:
        # Pousse doucement dans la zone modérée si le modèle était trop bas
        if boosted < 0.45:
            boosted = 0.45
        # Bloque l'entrée en zone critique si aucun gros signal rouge n'est levé
        boosted = min(boosted, 0.69)
    else:
        # Pas d'anomalies cliniques majeures trouvées
        boosted = min(boosted, 0.40) if probability < 0.42 else boosted

    boosted = max(0.0, min(boosted, 0.98))

    return {
        "adjusted_probability": round(boosted, 4),
        "clinical_alerts": alerts,
        "model_probability": round(probability, 4),
        "rules_applied": len(alerts) > 0,
    }


def infer(features: dict) -> tuple[float, dict[str, float], dict]:
    _, selected = transform_for_model(features)
    probability = float(bundle.model.predict_proba(selected)[0][1])
    logger.debug("pkl_prediction probability=%s", probability)
    
    importance = build_local_importance(features)
    clinical   = apply_clinical_rules(features, probability)
    
    return round(clinical["adjusted_probability"], 4), importance, clinical


def build_local_importance(features: dict) -> dict[str, float]:
    weights = {
        "amh": 0.65, "fsh": 0.2, "lh": 0.35,
        "fsh_lh_ratio": 0.45, "lh_fsh_ratio": 0.9,
        "prolactin": 0.2, "glucose": 0.25,
        "follicle_count": 0.65,
        "weight_gain": 0.25, "hair_growth": 0.3,
        "skin_darkening": 0.25, "pimples": 0.2,
        "hair_loss": 0.2, "cycle_irregular": 0.35,
    }
    contributions: dict[str, float] = {}
    for key, weight in weights.items():
        value = _float(features.get(key))
        if value is None:
            continue
        scale = 100 if key == "glucose" else 10
        contributions[key] = round(weight * value / scale, 4)
    return contributions


def classify_risk(probability: float) -> str:
    if probability >= 0.72:
        return "high"
    if probability >= 0.42:
        return "moderate"
    return "low"


def confidence_from_inputs(features: dict) -> float:
    required = [name for name in MEDICAL_FEATURES if name not in {"medical_comment"}]
    populated = sum(1 for name in required if features.get(name) not in (None, "", "null"))
    return round(min(0.55 + populated * 0.025, 0.96), 2)


def build_recommendations(risk_level: str) -> list[str]:
    base = [
        "Interpréter le bilan SOPK avec les données hormonales, métaboliques et folliculaires.",
        "Vérifier la cohérence entre le score IA, les symptômes et l'examen clinique.",
    ]
    if risk_level == "high":
        return base + [
            "Prioriser une prise en charge gynécologique / endocrinologique.",
            "Évaluer le risque métabolique (HOMA-IR, HGPO) et le projet de fertilité de façon rapprochée.",
        ]
    if risk_level == "moderate":
        return base + ["Compléter ou recontrôler les marqueurs anormaux avant conclusion définitive."]
    return base + ["Maintenir un suivi standard si les troubles du cycle ou de fertilité persistent."]


from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

logger = logging.getLogger("xai-service.explainer")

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

DISPLAY_LABELS = {
    "AMH(ng/mL)":          "AMH",
    "FSH(mIU/mL)":         "FSH",
    "LH(mIU/mL)":          "LH",
    "FSH/LH":              "Rapport FSH/LH",
    "Ratio_LH_FSH":        "Ratio LH/FSH",
    "PRL(ng/mL)":          "Prolactine",
    "Follicle No. (L)":    "Follicules gauche",
    "Follicle No. (R)":    "Follicules droit",
    "Follicle_Total":      "Total follicules",
    "Weight gain(Y/N)":    "Prise de poids",
    "hair growth(Y/N)":    "Pilosite excessive",
    "Skin darkening (Y/N)":"Assombrissement peau",
    "Pimples(Y/N)":        "Acne",
    "Hair loss(Y/N)":      "Perte de cheveux",
    "Cycle(R/I)":          "Cycle irregulier",
    "RBS(mg/dl)":          "Glycemie RBS",
}


class ShapBundle:
    def __init__(self) -> None:
        self.model_path   = MODEL_DIR / "model.pkl"
        self.imputer_path = MODEL_DIR / "imputer.pkl"
        self.scaler_path  = MODEL_DIR / "scaler.pkl"
        self.features_path = MODEL_DIR / "final_features.pkl"   # contient une liste de noms de colonnes

        logger.info(
            "xai_loading_pkl_bundle model_path=%s imputer_path=%s scaler_path=%s features_path=%s",
            self.model_path, self.imputer_path, self.scaler_path, self.features_path,
        )

        self.model   = joblib.load(self.model_path)
        self.imputer = joblib.load(self.imputer_path)
        self.scaler  = joblib.load(self.scaler_path)

        # final_features.pkl contient soit un objet RFE soit une liste de noms
        raw = joblib.load(self.features_path)
        if isinstance(raw, list):
            # nouveau format : liste de noms de colonnes Kaggle
            self.final_features = raw
        else:
            # ancien format : objet RFE — on extrait les noms
            self.final_features = list(np.array(MODEL_COLUMNS)[raw.support_])

        logger.info(
            "xai_model_loaded_successfully model=%s selected_features=%s features=%s",
            type(self.model).__name__,
            len(self.final_features),
            self.final_features,
        )

        # KernelExplainer sur le stacking complet
        # On utilise un background minimal pour demarrer (sera remplace au 1er appel si besoin)
        self.explainer = None  # initialise au premier appel


def _float(value: Any) -> float | None:
    if value in (None, "", "null"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def build_model_frame(features: dict) -> pd.DataFrame:
    """Construit le DataFrame complet avec toutes les colonnes Kaggle."""
    row = {col: np.nan for col in MODEL_COLUMNS}

    fsh = _float(features.get("fsh"))
    lh  = _float(features.get("lh"))
    fl  = _float(features.get("follicle_left"))
    fr  = _float(features.get("follicle_right"))

    row["FSH(mIU/mL)"]      = fsh
    row["LH(mIU/mL)"]       = lh
    row["FSH/LH"]            = round(fsh / lh, 4)  if fsh and lh  and lh  > 0 else np.nan
    row["Ratio_LH_FSH"]      = round(lh  / fsh, 4) if lh  and fsh and fsh > 0 else np.nan
    row["AMH(ng/mL)"]        = _float(features.get("amh"))
    row["PRL(ng/mL)"]        = _float(features.get("prolactin"))
    row["RBS(mg/dl)"]        = _float(features.get("rbs"))
    row["Follicle No. (L)"]  = fl
    row["Follicle No. (R)"]  = fr
    row["Follicle_Total"]    = (fl + fr) if fl is not None and fr is not None else np.nan
    row["Weight gain(Y/N)"]  = _float(features.get("weight_gain"))
    row["hair growth(Y/N)"]  = _float(features.get("hair_growth"))
    row["Skin darkening (Y/N)"] = _float(features.get("skin_darkening"))
    row["Pimples(Y/N)"]      = _float(features.get("pimples"))
    row["Hair loss(Y/N)"]    = _float(features.get("hair_loss"))
    row["Cycle(R/I)"]        = _float(features.get("cycle"))

    return pd.DataFrame([row], columns=MODEL_COLUMNS)


def explain_contributions(features: dict, fallback_importance: dict[str, float] | None = None) -> list[dict]:
    fallback_importance = fallback_importance or {}
    try:
        # 1. Construire le frame complet
        frame = build_model_frame(features)

        # 2. Imputation + Scaling sur toutes les colonnes
        imputed = bundle.imputer.transform(frame)
        scaled  = bundle.scaler.transform(pd.DataFrame(imputed, columns=MODEL_COLUMNS))

        # 3. Selection des final_features
        scaled_df = pd.DataFrame(scaled, columns=MODEL_COLUMNS)
        selected  = scaled_df[bundle.final_features]

        logger.debug(
            "xai_input_shape frame_shape=%s selected_shape=%s features=%s",
            frame.shape, selected.shape, bundle.final_features,
        )

        # 4. KernelExplainer sur le stacking complet
        if bundle.explainer is None:
            logger.info("xai_init_kernel_explainer")
            background = shap.kmeans(selected, min(10, len(selected)))
            bundle.explainer = shap.KernelExplainer(
                model=bundle.model.predict_proba,
                data=background,
            )

        shap_values = bundle.explainer.shap_values(selected, nsamples=256, silent=True)

        # 5. Extraire classe 1 (PCOS positif)
        if isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
            values = shap_values[0, :, 1]
        else:
            values = shap_values[1][0]

        # 6. Construire les facteurs
        factors = []
        for feature, impact in zip(bundle.final_features, values):
            display_name = DISPLAY_LABELS.get(feature, feature)
            factors.append({
                "feature":     display_name,
                "raw_feature": feature,
                "value":       features.get(feature),
                "impact":      round(float(impact), 4),
                "direction":   "positive" if impact >= 0 else "negative",
                "label":       "Augmente le risque" if impact >= 0 else "Reduit le risque",
            })

        return sorted(factors, key=lambda x: abs(x["impact"]), reverse=True)[:6]

    except Exception:
        logger.exception("shap_explanation_failed_using_fallback")
        return [
            {
                "feature":     key,
                "raw_feature": key,
                "value":       features.get(key),
                "impact":      round(float(val), 4),
                "direction":   "positive" if val >= 0 else "negative",
                "label":       "Augmente le risque" if val >= 0 else "Reduit le risque",
            }
            for key, val in sorted(fallback_importance.items(), key=lambda x: abs(x[1]), reverse=True)[:6]
        ]


bundle = ShapBundle()
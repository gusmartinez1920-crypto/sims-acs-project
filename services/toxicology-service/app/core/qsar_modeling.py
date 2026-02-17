"""
QSAR Prediction Engine — Molecular descriptor calculation and risk classification.

Uses a trained Random Forest model for classification when available,
with automatic fallback to threshold-based rules.
"""

import os
import pickle
import logging
from rdkit import Chem
from rdkit.Chem import Descriptors, Crippen

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Load trained model (if available) ────────────────────────────────

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'qsar_model.pkl')
_model_data = None


def _load_model():
    """Load the trained QSAR model from disk."""
    global _model_data
    if _model_data is not None:
        return _model_data

    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, 'rb') as f:
                _model_data = pickle.load(f)
            logger.info(
                f"ML model loaded: {_model_data['n_training_samples']} training samples, "
                f"CV accuracy {_model_data['cv_accuracy']:.1%}"
            )
            return _model_data
        except Exception as e:
            logger.warning(f"Failed to load ML model: {e}")

    logger.info("No ML model found — using threshold-based fallback")
    return None


def _classify_with_model(features):
    """Classify using trained Random Forest model."""
    model_data = _load_model()
    if model_data is None:
        return None, 0.0, "Threshold-Fallback"

    model = model_data['model']
    le = model_data['label_encoder']

    # Predict class and probability
    import numpy as np
    X = np.array(features).reshape(1, -1)
    pred_class = model.predict(X)[0]
    probabilities = model.predict_proba(X)[0]
    confidence = float(probabilities.max())

    risk_label = le.inverse_transform([pred_class])[0]
    return risk_label, confidence, "RandomForest"


def _classify_with_thresholds(logp):
    """Fallback: threshold-based classification."""
    if logp > 5.0:
        return "Alto (Potencial Bioacumulativo)"
    elif 3.0 < logp <= 5.0:
        return "Moderado"
    else:
        return "Baixo (Sustentável)"


# ── Main prediction function ────────────────────────────────────────

def predict_toxicity(smiles):
    """
    Comprehensive cheminformatics analysis via RDKit.
    Returns physicochemical descriptors, Lipinski compliance,
    ML-based risk classification, and surrogate LCA estimates.
    """

    # 1. Input validation
    if not smiles or not isinstance(smiles, str):
        logger.error("Recebido SMILES nulo ou inválido.")
        return {
            "error": "SMILES_NULL",
            "toxic_risk": "N/A",
            "logp": 0.0, "mw": 0.0
        }

    try:
        # 2. RDKit molecule object
        mol = Chem.MolFromSmiles(smiles)
        if not mol:
            logger.warning(f"RDKit falhou ao processar SMILES: {smiles}")
            return {
                "error": "INVALID_STRUCTURE",
                "toxic_risk": "Erro Estrutural",
                "logp": 0.0, "mw": 0.0
            }

        # ── 3. Core Descriptors ──────────────────────────────────

        logp = Crippen.MolLogP(mol)
        mw = Descriptors.MolWt(mol)
        tpsa = Descriptors.TPSA(mol)

        # ── 4. Extended Descriptors (Lipinski) ───────────────────

        hbd = Descriptors.NumHDonors(mol)
        hba = Descriptors.NumHAcceptors(mol)
        rotatable_bonds = Descriptors.NumRotatableBonds(mol)

        lipinski_violations = sum([
            logp > 5.0,
            mw > 500.0,
            hbd > 5,
            hba > 10
        ])

        # ── 5. Risk Classification (ML or Threshold) ────────────

        features = [logp, mw, tpsa, hbd, hba, rotatable_bonds]

        ml_risk, ml_confidence, ml_method = _classify_with_model(features)

        if ml_risk is not None:
            risk = ml_risk
        else:
            risk = _classify_with_thresholds(logp)
            ml_confidence = 1.0  # Thresholds are deterministic

        # ── 6. Applicability Domain ──────────────────────────────

        ad_status = "Dentro do Domínio" if 100 <= mw <= 600 else "Fora do Domínio (Incerteza Alta)"

        # ── 7. Surrogate LCA Estimates ───────────────────────────

        aquatic_tox = min(100, max(0, (logp / 10.0) * 60 + (1 - mw / 800) * 40))
        biodeg = min(100, max(0, 100 - (mw / 8) - (rotatable_bonds * 3)))
        sustainability = min(100, max(0,
            (100 - aquatic_tox) * 0.4 +
            biodeg * 0.3 +
            (100 - lipinski_violations * 25) * 0.3
        ))

        return {
            "logp": round(logp, 2),
            "mw": round(mw, 2),
            "tpsa": round(tpsa, 2),
            "hbd": hbd,
            "hba": hba,
            "rotatable_bonds": rotatable_bonds,
            "lipinski_violations": lipinski_violations,
            "toxic_risk": risk,
            "ml_confidence": round(ml_confidence, 3),
            "ml_method": ml_method,
            "applicability_domain": ad_status,
            "aquatic_toxicity": round(aquatic_tox, 1),
            "biodegradability": round(biodeg, 1),
            "sustainability_score": round(sustainability, 1),
            "status": "SUCCESS"
        }

    except Exception as e:
        logger.error(f"Erro interno no motor RDKit: {str(e)}")
        return {"error": "INTERNAL_PROCESSING_ERROR"}
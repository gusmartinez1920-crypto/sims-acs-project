"""
QSAR Model Trainer — Trains a Random Forest classifier for toxicological risk.

Uses the curated training dataset (training_data.py) to build a model
that predicts risk class from molecular descriptors.

Usage (standalone):
    python train_model.py

The trained model is saved as qsar_model.pkl in the same directory.
"""

import os
import pickle
import logging
import numpy as np

from rdkit import Chem
from rdkit.Chem import Descriptors, Crippen
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report

from training_data import TRAINING_COMPOUNDS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Feature names (must match qsar_modeling.py)
FEATURE_NAMES = ['logp', 'mw', 'tpsa', 'hbd', 'hba', 'rotatable_bonds']

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'qsar_model.pkl')


def compute_descriptors(smiles):
    """Compute molecular descriptors from SMILES string."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None

    return [
        Crippen.MolLogP(mol),           # LogP
        Descriptors.MolWt(mol),          # MW
        Descriptors.TPSA(mol),           # TPSA
        Descriptors.NumHDonors(mol),     # HBD
        Descriptors.NumHAcceptors(mol),  # HBA
        Descriptors.NumRotatableBonds(mol),  # Rotatable Bonds
    ]


def prepare_dataset():
    """Convert training compounds to feature matrix and labels."""
    X = []
    y = []
    skipped = []

    for name, smiles, risk_class in TRAINING_COMPOUNDS:
        features = compute_descriptors(smiles)
        if features is None:
            skipped.append(name)
            continue
        X.append(features)
        y.append(risk_class)

    if skipped:
        logger.warning(f"Skipped {len(skipped)} compounds (invalid SMILES): {skipped}")

    return np.array(X), np.array(y)


def train(save=True):
    """Train Random Forest classifier and optionally save to disk."""
    print("\n" + "=" * 60)
    print("  SIMS QSAR Model Trainer — Random Forest")
    print("=" * 60)

    # 1. Prepare dataset
    X, y = prepare_dataset()
    print(f"\n[DATA] {len(X)} compounds, {len(FEATURE_NAMES)} features")
    print(f"       Features: {', '.join(FEATURE_NAMES)}")

    # Class distribution
    unique, counts = np.unique(y, return_counts=True)
    for cls, cnt in zip(unique, counts):
        print(f"       {cls}: {cnt} compounds")

    # 2. Encode labels
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)

    # 3. Train Random Forest
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        min_samples_split=3,
        min_samples_leaf=2,
        class_weight='balanced',  # Handle class imbalance
        random_state=42,
        n_jobs=-1
    )

    # 4. Cross-validation
    print("\n[VALIDATION] 5-fold Stratified Cross-Validation")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # Handle case where some classes have few samples
    min_class_count = min(counts)
    if min_class_count < 5:
        n_splits = min(5, min_class_count)
        cv = StratifiedKFold(n_splits=max(2, n_splits), shuffle=True, random_state=42)
        print(f"  (Adjusted to {max(2, n_splits)}-fold due to small class sizes)")

    scores = cross_val_score(model, X, y_encoded, cv=cv, scoring='accuracy')
    print(f"  Accuracy: {scores.mean():.3f} ± {scores.std():.3f}")
    print(f"  Per-fold: {[f'{s:.3f}' for s in scores]}")

    # 5. Train final model on all data
    model.fit(X, y_encoded)

    # Full-data classification report
    y_pred = model.predict(X)
    print(f"\n[REPORT] Training Set Performance")
    print(classification_report(y_encoded, y_pred, target_names=le.classes_))

    # 6. Feature importance
    print("[FEATURES] Importance Ranking:")
    importances = model.feature_importances_
    sorted_idx = np.argsort(importances)[::-1]
    for rank, idx in enumerate(sorted_idx, 1):
        bar = "█" * int(importances[idx] * 30)
        print(f"  {rank}. {FEATURE_NAMES[idx]:20s} {importances[idx]:.3f} {bar}")

    # 7. Save model
    if save:
        model_data = {
            'model': model,
            'label_encoder': le,
            'feature_names': FEATURE_NAMES,
            'n_training_samples': len(X),
            'cv_accuracy': float(scores.mean()),
            'cv_std': float(scores.std()),
        }
        with open(MODEL_PATH, 'wb') as f:
            pickle.dump(model_data, f)
        print(f"\n[✓] Model saved to: {MODEL_PATH}")
        print(f"    CV Accuracy: {scores.mean():.1%} ± {scores.std():.1%}")

    print("=" * 60)
    return model, le


if __name__ == "__main__":
    train()

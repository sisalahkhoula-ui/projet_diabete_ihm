import numpy as np

ZEROS = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]

def zeros_en_nan(X):
    """Remplace les zéros impossibles par NaN (valeur manquante)."""
    X = X.copy()
    for c in ZEROS:
        X[c] = X[c].replace(0, np.nan)
    return X

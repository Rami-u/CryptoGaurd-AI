"""Bundle the modern desktop launcher and its verified offline assets.
Model estimators need explicit imports because joblib loads them at runtime.
"""
from pathlib import Path

root = Path(SPECPATH)
assets = [
    ("frontend/dist/index.html", "frontend/dist"),
    ("ai/models/MANIFEST.json", "ai/models"),
    ("ai/models/TRAINING_INFO.json", "ai/models"),
    ("ai/models/password_model.joblib", "ai/models"),
    ("ai/models/detector_model.joblib", "ai/models"),
    ("data/common_passwords.txt", "data"),
    ("docs/benchmarks.csv", "docs"),
]
analysis = Analysis(
    [str(root / "desktop.py")],
    pathex=[str(root)],
    datas=[(str(root / source), destination) for source, destination in assets],
    hiddenimports=[
        "ai.detector_features",
        "ai.password_features",
        "sklearn._loss.link",
        "sklearn._loss.loss",
        "sklearn.ensemble._forest",
        "sklearn.ensemble._hist_gradient_boosting.binning",
        "sklearn.ensemble._hist_gradient_boosting.gradient_boosting",
        "sklearn.ensemble._hist_gradient_boosting.predictor",
        "sklearn.feature_extraction.text",
        "sklearn.linear_model._logistic",
        "sklearn.linear_model._stochastic_gradient",
        "sklearn.pipeline",
        "sklearn.preprocessing._data",
        "sklearn.preprocessing._function_transformer",
        "sklearn.preprocessing._label",
        "sklearn.tree._classes",
        "sklearn.tree._tree",
    ],
    excludes=["tkinter", "customtkinter", "matplotlib", "IPython", "pytest"],
)
archive = PYZ(analysis.pure)
executable = EXE(
    archive, analysis.scripts, analysis.binaries, analysis.datas,
    name="CryptoGuardAI", console=False, upx=False,
)

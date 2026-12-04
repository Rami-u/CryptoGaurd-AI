"""Re-export V2 feature transformers from ai/ for backward compatibility with experiment scripts.
Production joblib models bind to ai.password_features and ai.detector_features so runtime never imports training/.
"""
from ai.detector_features import contextual_features
from ai.password_features import extended_characteristics

__all__ = ["contextual_features", "extended_characteristics"]

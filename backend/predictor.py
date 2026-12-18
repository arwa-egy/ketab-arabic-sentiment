"""
predictor.py - loads the trained LSTM once and serves predictions.

Nothing is re-implemented here: cleaning, tokenizing and padding come from
the project's own  arabic_sentiment_model/preprocessing.py  (the single
source of truth used by the training notebook). The only thing this module
adds is access to the raw sigmoid probability, so the UI can show how the
model's confidence is split between the two classes.
"""

import json
import logging
import os
import sys
import threading
from pathlib import Path

log = logging.getLogger("ketab.predictor")

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = Path(os.environ.get("KETAB_MODEL_DIR", ROOT / "arabic_sentiment_model"))

# Arabic display names for the labels stored in config.json["labels"].
LABELS_AR = {"Positive": "إيجابي", "Negative": "سلبي"}


class ArtifactsMissing(RuntimeError):
    """An essential file produced by the training notebook is missing."""


class InvalidInput(ValueError):
    """The submitted review cannot be analysed. `code` is machine readable."""

    def __init__(self, code: str, message: str, message_ar: str):
        super().__init__(message)
        self.code = code
        self.message = message
        self.message_ar = message_ar


def _check_artifacts() -> None:
    required = ["config.json", "preprocessing.py", "arabic_sentiment_lstm.keras"]
    missing = [n for n in required if not (MODEL_DIR / n).is_file()]
    if not (MODEL_DIR / "tokenizer.pkl").is_file() and not (MODEL_DIR / "tokenizer.json").is_file():
        missing.append("tokenizer.pkl (or tokenizer.json)")
    if missing:
        raise ArtifactsMissing(
            f"Missing model artifacts in '{MODEL_DIR}': {', '.join(missing)}. "
            "Re-run the export cells of the training notebook."
        )


class SentimentPredictor:
    def __init__(self) -> None:
        _check_artifacts()
        # Reuse the training project's preprocessing module (no copy).
        sys.path.insert(0, str(MODEL_DIR))
        import preprocessing  # noqa: E402  (module lives in MODEL_DIR)

        self._pp = preprocessing
        log.info("Loading model, tokenizer and config from %s", MODEL_DIR)
        self.model, self.tokenizer, self.config = preprocessing.load_artifacts(str(MODEL_DIR))

        self.max_len = int(self.config["max_len"])
        self.threshold = float(self.config.get("threshold", 0.5))
        labels = self.config["labels"]                 # {"0": "Negative", "1": "Positive"}
        self.neg_label, self.pos_label = labels["0"], labels["1"]
        self.oov_index = self.tokenizer.word_index.get(self.config.get("oov_token", "<OOV>"))
        self._lock = threading.Lock()                  # one Keras call at a time

        eval_path = MODEL_DIR / "evaluation_results.json"
        self.evaluation = (
            json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.is_file() else None
        )
        self.predict("رواية جميلة")                     # warm-up (builds the predict graph)
        log.info("Model ready (input shape %s)", self.model.input_shape)

    # ------------------------------------------------------------------ API
    def predict(self, text: str) -> dict:
        if not isinstance(text, str) or not text.strip():
            raise InvalidInput("empty_text", "Please enter a review.", "الرجاء كتابة مراجعة أولًا.")

        cleaned = self._pp.clean_text(text)
        if not cleaned:
            raise InvalidInput(
                "no_arabic_text",
                "The text contains no Arabic letters. Please write the review in Arabic.",
                "لا يحتوي النص على حروف عربية. الرجاء كتابة المراجعة باللغة العربية.",
            )

        # Same path as preprocessing.predict_sentiment: clean -> tokenize -> pad.
        x = self._pp.texts_to_padded([text], self.tokenizer, self.config)
        with self._lock:
            prob_pos = float(self.model.predict(x, verbose=0)[0][0])

        is_pos = prob_pos >= self.threshold
        confidence = prob_pos if is_pos else 1.0 - prob_pos
        label = self.pos_label if is_pos else self.neg_label

        seq = self.tokenizer.texts_to_sequences([cleaned])[0]
        unknown = sum(1 for i in seq if i == self.oov_index) if self.oov_index else 0
        return {
            "sentiment": label.lower(),
            "sentiment_ar": LABELS_AR.get(label, label),
            "confidence": round(confidence, 4),
            "probabilities": {
                "positive": round(prob_pos, 4),
                "negative": round(1.0 - prob_pos, 4),
            },
            "word_count": len(seq),
            "max_len": self.max_len,
            "truncated": len(seq) > self.max_len,
            "unknown_ratio": round(unknown / len(seq), 3) if seq else 0.0,
        }

    def info(self) -> dict:
        layers = []
        for layer in self.model.layers:
            item = {"type": layer.__class__.__name__}
            for attr in ("input_dim", "output_dim", "units", "activation", "rate", "mask_zero"):
                if hasattr(layer, attr):
                    value = getattr(layer, attr)
                    item[attr] = value.__name__ if callable(value) else value
            layers.append(item)
        cfg = self.config
        return {
            "config": {k: cfg.get(k) for k in (
                "project", "model_type", "max_len", "padding", "truncating",
                "num_words", "oov_token", "threshold", "labels", "trained_with")},
            "layers": layers,
            "parameters": int(self.model.count_params()),
            "evaluation": self.evaluation,
        }

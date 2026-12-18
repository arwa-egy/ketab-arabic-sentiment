"""
preprocessing.py  -  Arabic Book Review Sentiment Analysis (LSTM)
===================================================================
This file is the SINGLE source of truth for text preprocessing. It is
imported by the training notebook AND by the FastAPI backend, so the text
the model sees at prediction time is cleaned exactly like at training time.

Typical backend usage:

    import sys
    sys.path.insert(0, "arabic_sentiment_model")      # folder with the files
    from preprocessing import load_artifacts, predict_sentiment

    model, tokenizer, config = load_artifacts("arabic_sentiment_model")
    result = predict_sentiment("رواية رائعة وممتعة جدا", model, tokenizer, config)
    # {"sentiment": "Positive", "confidence": 0.94, "original_text": "..."}

predict_sentiment() raises ValueError when the review is empty after cleaning
(for example an empty string or text containing no Arabic letters). The
backend should turn that into an HTTP 400/422 response.
"""

import html
import json
import os
import pickle
import re

# ---------------------------------------------------------------------------
# Regular expressions and character maps
# ---------------------------------------------------------------------------
HTML_TAG_RE = re.compile(r"<[^>]+>")
URL_RE = re.compile(r"(?:https?://|ftp://|www\.)\S+|\S+@\S+\.\S+", re.IGNORECASE)
# Arabic diacritics (tashkeel), Quranic marks and the dagger alef
DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
TATWEEL = "\u0640"
# Everything that is NOT a basic Arabic letter or whitespace becomes a space
# (this removes punctuation, symbols, digits, emojis and Latin characters).
NON_ARABIC_RE = re.compile(r"[^\u0621-\u063A\u0641-\u064A\s]")
# Letters stretched 3+ times ("رائععععع") are collapsed to one letter
ELONGATION_RE = re.compile(r"(.)\1{2,}")
SPACES_RE = re.compile(r"\s+")

# Letter normalization: alef variants -> ا, alef maqsura -> ي, ta marbuta -> ه,
# plus Persian variants of kaf / yeh that sometimes appear in Arabic text.
NORMALIZATION_MAP = str.maketrans({
    "\u0623": "\u0627",  # أ -> ا
    "\u0625": "\u0627",  # إ -> ا
    "\u0622": "\u0627",  # آ -> ا
    "\u0671": "\u0627",  # ٱ -> ا
    "\u0649": "\u064A",  # ى -> ي
    "\u0629": "\u0647",  # ة -> ه
    "\u06CC": "\u064A",  # ی -> ي
    "\u06A9": "\u0643",  # ک -> ك
})

# Negation words are IMPORTANT for sentiment ("not good" vs "good").
# No stop-word removal is performed, so all of them are preserved. They are
# listed here (already normalized) so the notebook can verify that.
NEGATION_WORDS = {
    "لا", "لم", "لن", "ما", "ليس", "ليست", "ليسوا", "لست", "لسنا",
    "غير", "بدون", "دون", "بلا", "عدم", "مش", "ولا",
}


def clean_text(text) -> str:
    """Clean one Arabic review. Returns "" when nothing usable is left."""
    if text is None or not isinstance(text, str):
        return ""
    text = html.unescape(text)                  # &quot; -> "
    text = HTML_TAG_RE.sub(" ", text)           # remove HTML tags
    text = URL_RE.sub(" ", text)                # remove URLs / e-mails
    text = DIACRITICS_RE.sub("", text)          # remove diacritics
    text = text.replace(TATWEEL, "")            # remove Tatweel (ـ)
    text = text.translate(NORMALIZATION_MAP)    # normalize Arabic letters
    text = NON_ARABIC_RE.sub(" ", text)         # remove punctuation/symbols
    text = ELONGATION_RE.sub(r"\1", text)       # collapse repeated letters
    text = SPACES_RE.sub(" ", text).strip()     # normalize spaces
    return text


def contains_negation(text: str) -> bool:
    """True if the cleaned text contains at least one negation word."""
    return any(tok in NEGATION_WORDS for tok in text.split())


# ---------------------------------------------------------------------------
# Keras helpers (imported lazily so that clean_text works without TensorFlow)
# ---------------------------------------------------------------------------
def pad_sequences_compat(sequences, max_len, padding="post", truncating="post"):
    """pad_sequences that works with both TF-Keras and standalone Keras 3."""
    try:
        from tensorflow.keras.preprocessing.sequence import pad_sequences
    except ImportError:
        from keras.utils import pad_sequences
    return pad_sequences(sequences, maxlen=max_len, padding=padding,
                         truncating=truncating)


def load_tokenizer(model_dir: str):
    """Load the fitted Keras Tokenizer (tokenizer.pkl, JSON as fallback)."""
    pkl_path = os.path.join(model_dir, "tokenizer.pkl")
    try:
        with open(pkl_path, "rb") as f:
            return pickle.load(f)
    except Exception as pickle_error:
        json_path = os.path.join(model_dir, "tokenizer.json")
        if not os.path.exists(json_path):
            raise RuntimeError(
                f"Could not unpickle {pkl_path} ({pickle_error}). Install the "
                "same TensorFlow version listed in requirements.txt."
            ) from pickle_error
        try:
            from tensorflow.keras.preprocessing.text import tokenizer_from_json
        except ImportError:
            from keras.preprocessing.text import tokenizer_from_json
        with open(json_path, "r", encoding="utf-8") as f:
            return tokenizer_from_json(f.read())


def load_artifacts(model_dir: str):
    """Load (model, tokenizer, config) from the exported folder."""
    try:
        from tensorflow.keras.models import load_model
    except ImportError:
        from keras.models import load_model

    with open(os.path.join(model_dir, "config.json"), "r", encoding="utf-8") as f:
        config = json.load(f)
    model = load_model(os.path.join(model_dir, config["model_file"]))
    tokenizer = load_tokenizer(model_dir)
    return model, tokenizer, config


def texts_to_padded(texts, tokenizer, config):
    """Clean -> tokenize -> pad a list of raw reviews (training pipeline)."""
    cleaned = [clean_text(t) for t in texts]
    sequences = tokenizer.texts_to_sequences(cleaned)
    return pad_sequences_compat(
        sequences, config["max_len"],
        padding=config.get("padding", "post"),
        truncating=config.get("truncating", "post"),
    )


def predict_sentiment(text, model, tokenizer, config) -> dict:
    """Predict the sentiment of ONE raw Arabic review.

    Returns {"sentiment": "Positive"|"Negative",
             "confidence": float in [0.5, 1.0],
             "original_text": <the text exactly as submitted>}
    """
    cleaned = clean_text(text)
    if not cleaned:
        raise ValueError(
            "The review is empty after cleaning. Please send Arabic text."
        )
    x = texts_to_padded([text], tokenizer, config)
    prob_positive = float(model.predict(x, verbose=0)[0][0])
    threshold = float(config.get("threshold", 0.5))
    is_positive = prob_positive >= threshold
    confidence = prob_positive if is_positive else 1.0 - prob_positive
    return {
        "sentiment": "Positive" if is_positive else "Negative",
        "confidence": round(confidence, 4),
        "original_text": text,
    }

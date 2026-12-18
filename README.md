<div align="center">

<img src="assets/banner.svg" alt="KETAB - Arabic Book Review Sentiment" width="100%"/>

### اكتب مراجعة كتاب بالعربي… والموديل يقولك إيجابية ولا سلبية 📖

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9--3.11-3776AB?logo=python&logoColor=white">
  <img alt="TensorFlow" src="https://img.shields.io/badge/TensorFlow-2.15.1-FF6F00?logo=tensorflow&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white">
  <img alt="Frontend" src="https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JS-E34F26?logo=html5&logoColor=white">
  <img alt="Platform" src="https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?logo=windows&logoColor=white">
  <img alt="Offline" src="https://img.shields.io/badge/runs-100%25%20offline-2ea44f">
</p>

<p>
  <a href="#-quick-start"><b>Quick start</b></a> ·
  <a href="#-screenshots"><b>Screenshots</b></a> ·
  <a href="#-how-it-works"><b>How it works</b></a> ·
  <a href="#-api"><b>API</b></a> ·
  <a href="#-troubleshooting"><b>Troubleshooting</b></a>
</p>

</div>

---

## ✨ What is KETAB?

**KETAB (كتاب)** is a small local web app built around **an LSTM model trained from scratch** on
[LABR](https://github.com/mohamedadaly/LABR) (Large-Scale Arabic Book Reviews).
Type an Arabic book review, press **Analyze**, and get **إيجابي (positive)** or **سلبي (negative)**
together with the model's confidence.

| | |
|---|---|
| 🧠 **Own model** | Embedding → LSTM → Dense, trained in the included notebook |
| 🖥️ **One-click start** | Double-click `start.bat` and the website opens |
| 🔒 **Private** | No cloud, no external API, no database. Everything stays on your PC |
| 📴 **Offline** | Fonts are bundled; no internet needed after the first install |
| 🌐 **RTL interface** | Arabic-first design with a two-sided confidence meter |

> [!NOTE]
> About one prediction in four is wrong on held-out data (accuracy ≈ 74%). Treat the output as an
> indication, not a verdict.

---

## 📸 Screenshots

> Put your screenshots in `docs/screenshots/` using the file names below and they will show up here.

<table>
  <tr>
    <td align="center"><b>Home / Analyze</b><br><img src="docs/screenshots/home.png" alt="Home page" width="420"></td>
    <td align="center"><b>Positive result</b><br><img src="docs/screenshots/positive.png" alt="Positive result" width="420"></td>
  </tr>
  <tr>
    <td align="center"><b>Negative result</b><br><img src="docs/screenshots/negative.png" alt="Negative result" width="420"></td>
    <td align="center"><b>About the model</b><br><img src="docs/screenshots/about.png" alt="About the model" width="420"></td>
  </tr>
</table>

<details>
<summary><b>📊 Training results (from the notebook)</b></summary>
<br>

<table>
  <tr>
    <td align="center"><b>Rating distribution</b><br><img src="plots/rating_distribution.png" width="300"></td>
    <td align="center"><b>Training curves</b><br><img src="plots/training_curves.png" width="380"></td>
    <td align="center"><b>Confusion matrix</b><br><img src="plots/confusion_matrix.png" width="280"></td>
  </tr>
</table>

</details>

---

## 🚀 Quick start

> **Windows 10/11 + Python 3.9 – 3.11** (3.11 recommended). TensorFlow 2.15.1 does **not** support Python 3.12+.

```bat
git clone https://github.com/arwa-egy/KETAB-Arabic-Sentiment.git
cd KETAB-Arabic-Sentiment
start.bat
```

Or simply **double-click `start.bat`**. It will:

1. reuse an existing virtual environment (`venv`, `.venv`, `env`, `.env`) or create `venv`;
2. run `pip install` **only if** something from `backend\requirements.txt` is missing (first run can take a few minutes);
3. start the server, wait for the model to load, then open **<http://127.0.0.1:8000/>**.

To quit: close the console, press `Ctrl+C`, or double-click **`stop.bat`**
(it only stops the server that `start.bat` launched).

<details>
<summary><b>Want to train the model yourself?</b></summary>
<br>

1. Download `reviews.tsv` from [LABR](https://github.com/mohamedadaly/LABR/blob/master/data/reviews.tsv) and put it in the project folder.
2. Open `Arabic_Book_Review_Sentiment_LSTM_LOCAL.ipynb` and **Run All**.
3. The notebook exports everything into `arabic_sentiment_model/`, which the backend loads in place.

</details>

---

## 🧩 How it works

```mermaid
flowchart LR
    A["📝 Arabic review"] --> B["clean_text<br/>(preprocessing.py)"]
    B --> C["Tokenizer<br/>texts_to_sequences"]
    C --> D["pad_sequences<br/>190 · post"]
    D --> E["🧠 LSTM model"]
    E --> F{"p(Positive) ≥ 0.5 ?"}
    F -- yes --> G["✅ إيجابي"]
    F -- no  --> H["❌ سلبي"]
```

The backend loads the artifacts exported by the notebook, **unchanged**:

| Artifact | Used for |
|---|---|
| `arabic_sentiment_lstm.keras` | the trained LSTM (loaded once at start-up) |
| `tokenizer.pkl` (+ `tokenizer.json` fallback) | tokenizer fitted on the training set only |
| `config.json` | `max_len=190`, post padding/truncating, threshold 0.5, label map |
| `preprocessing.py` | the same `clean_text` used in training, so no train/serve mismatch |
| `evaluation_results.json` | metrics shown in the "About the model" section |

### 🏗️ Model

`Embedding(8000×100, masked)` → `LSTM(64)` → `Dropout(0.5)` → `Dense(32, ReLU)` → `Dense(1, sigmoid)` · **844,353 parameters**

### 📈 Results (653 held-out reviews)

| Metric | Value |
|---|---|
| Accuracy | **74.1%** |
| Macro-F1 | **74.1%** |
| Precision / Recall (positive) | 73.9% / 74.6% |
| Confusion matrix | `[[240, 86], [83, 244]]` |

Data: balanced sample of 4,347 reviews (ratings 1–2 → negative, 4–5 → positive, 3 excluded)
→ 3,042 train / 652 validation / 653 test.

---

## 🗂️ Project structure

```text
KETAB-Arabic-Sentiment/
├── arabic_sentiment_model/      # exported model (.keras, tokenizer, config, preprocessing.py)
├── backend/
│   ├── app.py                   # FastAPI: /predict, /health, /model-info + serves the site
│   ├── predictor.py             # loads the model once, wraps the preprocessing pipeline
│   ├── run.py                   # launcher: free port, PID file, opens the browser
│   ├── check_env.py             # lets start.bat skip pip when everything is installed
│   └── requirements.txt
├── frontend/                    # static site (HTML / CSS / vanilla JS)
│   ├── index.html · css/style.css · js/app.js
│   └── assets/                  # favicon + bundled Amiri & Cairo fonts
├── plots/                       # training plots
├── docs/screenshots/            # README images
├── Arabic_Book_Review_Sentiment_LSTM_LOCAL.ipynb
├── start.bat · stop.bat
└── README.md
```

<details>
<summary><b>Why no React / Vite?</b></summary>
<br>
A Vite dev server would add Node.js, <code>npm install</code> and a second process to a one-click start.
The site is a single page, so plain HTML/CSS/JS served by the same FastAPI process gives one process,
one port, no Node, and works offline.
</details>

---

## 🔌 API

Base URL `http://127.0.0.1:8000` · interactive docs at **`/docs`**

<details open>
<summary><b>POST /predict</b></summary>
<br>

```bash
curl -X POST http://127.0.0.1:8000/predict \
     -H "Content-Type: application/json" \
     -d '{"text": "الكتاب رائع وممتع وأنصح الجميع بقراءته"}'
```

```json
{
  "sentiment": "positive",
  "sentiment_ar": "إيجابي",
  "confidence": 0.9088,
  "probabilities": { "positive": 0.9088, "negative": 0.0912 },
  "word_count": 6,
  "max_len": 190,
  "truncated": false,
  "unknown_ratio": 0.0
}
```

`confidence` is the probability of the predicted class (always ≥ 0.5): the **model's confidence, not a guarantee**.
`truncated` is `true` for reviews longer than 190 words. `unknown_ratio` is the share of words the tokenizer does not know.

</details>

<details>
<summary><b>GET /health · GET /model-info</b></summary>
<br>

```json
{ "status": "ok", "service": "ketab", "model_loaded": true }
```

`/health` returns HTTP 503 if the model could not be loaded.
`/model-info` returns the config, layer list, parameter count and `evaluation_results.json`.

</details>

<details>
<summary><b>Error codes</b></summary>
<br>

Errors use one shape: `{"error": {"code", "message", "message_ar"}}`

| HTTP | `code` | When |
|---|---|---|
| 400 | `empty_text` | empty / whitespace-only text |
| 422 | `no_arabic_text` | no Arabic letters after cleaning (English, digits, emoji) |
| 422 | `invalid_request` | missing `text`, wrong type, or invalid JSON |
| 422 | `text_too_long` | more than 5000 characters |
| 503 | `model_unavailable` | model failed to load (see the console) |
| 500 | `prediction_failed` | unexpected error (details in the console) |

</details>

---

## 🛠️ Troubleshooting

<details>
<summary><b>"Python 3.9, 3.10 or 3.11 was not found"</b></summary>
Install Python 3.11 (tick <i>Add to PATH</i> and keep the <i>py launcher</i>). TensorFlow 2.15.1 does not support 3.12+.
</details>

<details>
<summary><b><code>pip</code> fails while installing TensorFlow</b></summary>
Check the internet connection. If the error mentions a very long path, enable Windows long paths or move the project to a shorter path such as <code>C:\KETAB</code>.
A "Microsoft Visual C++ Redistributable" error → install the latest <i>VC++ 2015-2022 x64</i> redistributable.
</details>

<details>
<summary><b>"virtual environment … unsupported Python version"</b></summary>
An existing <code>venv</code> uses Python 3.12+. Rename/delete that folder and run <code>start.bat</code> again.
</details>

<details>
<summary><b>The browser opens but the page can't reach the server</b></summary>
Wait for "KETAB is ready" in the console (model loading takes a few seconds), then refresh.
</details>

<details>
<summary><b>Port 8000 is busy</b></summary>
KETAB picks the next free port and prints it. To force one: <code>set KETAB_PORT=9000</code> before <code>start.bat</code>.
</details>

<details>
<summary><b>"Missing model artifacts…"</b></summary>
A file is missing from <code>arabic_sentiment_model\</code>. Re-run the export cells of the notebook.
</details>

<details>
<summary><b>Using Linux / macOS?</b></summary>
The <code>.keras</code> file was saved on Windows, and Keras 2.15 on Linux/macOS cannot read its internal weight paths.
Re-save the model there from the notebook.
</details>

The server listens on `127.0.0.1` only, so it is not reachable from other computers on your network.

---

## 🙏 Credits

* Dataset: **LABR** by Mohamed Aly & Amir Atiya (ACL 2013) · <https://github.com/mohamedadaly/LABR>
* Fonts: **Amiri** and **Cairo** (SIL Open Font License, files included)

<div align="center">

Made with ❤️ by [**arwa-egy**](https://github.com/arwa-egy)

</div>

# TruthLens AI

Fake news, SMS spam and email phishing detection system.
Python · scikit-learn · Streamlit · SQLite (or MySQL) · Plotly

## 1. Setup (VS Code terminal, inside the `truthlens-ai` folder)

```bash
python -m venv venv
venv\Scripts\activate          # Windows      (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

## 2. Train the models

```bash
python -m src.train
```

With no datasets present, this trains on **synthetic demo data** so the app runs immediately.
Scores will be ~100%, which is **not real performance**. The app shows a warning when this happens.

## 3. Use REAL datasets (needed for honest results)

Download these (free) and put the files in `data/raw/`, then run `python -m src.train` again:

| Detector | Dataset | Files to place in `data/raw/` |
|---|---|---|
| SMS spam | UCI SMS Spam Collection (or the Kaggle `spam.csv` version) | `SMSSpamCollection` or `spam.csv` |
| Fake news | Kaggle "Fake and Real News Dataset" (ISOT) | `Fake.csv` and `True.csv` |
| Phishing email | Kaggle "Phishing Email Dataset" | any CSV with "phish" or "email" in its name |

Or prepare your own `data/<kind>.csv` (`kind` = `news`, `sms` or `email`) with two columns:
`text` and `label` (1 = fake/spam/phishing, 0 = real/legitimate).

Notes for the fake-news dataset: the loader removes the "CITY (Reuters) -" prefix that otherwise
lets a model "cheat". Even so, ISOT-trained models learn the *style of those sources* and will
generalise poorly to other news. Treat results as pattern detection, not fact-checking.

## 4. Run the app

```bash
streamlit run app.py
```

Sign up for an account on the first screen, then use the sidebar.

## Quick command-line test (no UI)

```bash
python -m src.predict "Congratulations! You won Rs 1,00,000. Click http://bit.ly/prize"
```

## Using MySQL instead of SQLite

```bash
pip install pymysql
set TRUTHLENS_DB=mysql
set MYSQL_HOST=localhost
set MYSQL_USER=root
set MYSQL_PASSWORD=your_password
set MYSQL_DB=truthlens          # create it first:  CREATE DATABASE truthlens;
```
(Mac/Linux: use `export` instead of `set`.) Tables are created automatically.

## Project layout

```
app.py                  login + navigation
pages/                  one file per screen (home, detectors, history, analytics, ...)
src/config.py           settings and content-type labels
src/preprocess.py       text cleaning + TF-IDF
src/data_loader.py      dataset loading / conversion
src/sample_data.py      synthetic demo data
src/train.py            trains LR / Naive Bayes / SVM / Random Forest, saves best
src/predict.py          inference
src/explain.py          rule-based flags, URL checks, risk score, top words
src/pdf_utils.py        PDF text extraction
src/db.py               users, history, settings, feedback
src/ui.py               shared Streamlit components
```

## How the risk score works

`risk = 0.8 x model_probability(0-100) + up to 20 points from rule-based red flags`
(urgent wording, suspicious links, money/credential requests, prize claims, account threats, sensational language...).

## Known limitations

- Detects writing *patterns*; it cannot verify whether a claim is true.
- Scanned (image-only) PDFs are not supported (no OCR).
- English-focused. Hindi/Hinglish needs training data in those languages.
- Passwords use PBKDF2 hashing, but this is a student-project login, not production authentication.

# MailGuard AI

MailGuard AI is a Flask application for inspecting suspicious messages and emails with a locally hosted, explainable text-classification model. It upgrades the original Email Spam Classifier rather than replacing it with an unrelated application.

> **Dataset limitation:** The bundled model artifacts and `dataset/spam.csv` originate from the UCI SMS Spam Collection. This is SMS data, not an email corpus. Email input is supported, but email-specific model quality has not been established. The application does not claim otherwise.

## Features

- Analyze pasted message text, email sender/subject/body, or `.eml` files
- Explain model results with influential terms, suspicious language patterns, and URL indicators
- Process labelled-message CSVs in batches and download predictions
- Authenticated, per-user prediction history with filtering, pagination, deletion, and export
- Opt-in only for saving message body and sender/subject; public predictions are not saved
- Dashboard charts derived from the signed-in user's actual prediction history
- Training-time model comparison and evaluation metadata
- Bundled pure-Python Naive Bayes model for Windows systems that block native ML extensions
- Responsive interface with light/dark theme
- Password hashing, CSRF protection, per-endpoint rate limits, file-size/row limits, and isolated history
- SQLAlchemy migrations, SQLite by default, configurable SQLAlchemy database URL

## Screenshots

Screenshots are intentionally omitted from the repository until captured from a working model-enabled deployment. Do not use mock or fabricated product screenshots.

## Architecture

```mermaid
flowchart TD
  Browser --> Flask
  Flask --> Auth[Flask-Login]
  Flask --> API[Routes and JSON API]
  API --> Prediction[Prediction service]
  Prediction --> Pipeline[TF-IDF and selected classifier]
  Prediction --> Metadata[Model metadata JSON]
  API --> History[SQLAlchemy prediction history]
  History --> SQLite[(SQLite or configured SQL database)]
  Browser --> Charts[Chart.js from live dashboard API]
```

### Request workflow

```mermaid
sequenceDiagram
  actor User
  participant UI as Flask UI
  participant Service as Prediction service
  participant Model as Trained pipeline
  participant DB as User history
  User->>UI: Submit text, email, or CSV
  UI->>Service: Validate and normalize message
  Service->>Model: Predict and calculate supported explanation
  Model-->>Service: Classification and feature signals
  Service-->>UI: Advisory result, indicators, model version
  opt Signed in and user opts in to retain content
    UI->>DB: Store content and email metadata for this user
  end
```

## Project layout

```text
app/
  __init__.py                 Flask factory, extensions, health endpoint
  models.py                   User and prediction history entities
  ml/prediction_service.py    Model loading, prediction, email parsing
  routes/                     UI, authentication, and JSON API
dataset/
  spam.csv                    Existing UCI SMS dataset
model/
  spam_classifier.pkl         Existing compatible model artifact
  tfidf_vectorizer.pkl        Existing vectorizer artifact
  metadata.json               Created by the modern training pipeline
  pure_python_nb.json         Standard-library fallback model and measured test results
scripts/
  train_model.py              Stratified model comparison/training
  train_pure_python_model.py  Standard-library fallback model trainer
  pure_python_nb.py           Multinomial Naive Bayes engine and JSON serialization
  prepare_dataset.py          Labelled CSV normalization
migrations/                   Flask-Migrate schema history
templates/                    Server-rendered accessible views
static/                       Responsive CSS and browser interactions
tests/                        Pytest coverage
app.py                        Local development entry point
wsgi.py                       WSGI entry point
```

## Local setup (Windows PowerShell)

Use Python 3.12 for a stable, widely supported runtime:

```powershell
# Confirm the Python launcher can see Python 3.12.
py -0p
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$env:SECRET_KEY = "use-a-long-random-local-secret"
python -m flask --app wsgi db upgrade
python app.py
```

If `py -3.12` is unavailable and `uv` is installed, create the environment from its Python 3.12 runtime instead:

```powershell
$python312 = (uv python find 3.12).Trim()
& $python312 -m venv .venv
```

Then continue with activation and installation above. Use an administrator-approved Python runtime on managed devices.

Then open `http://127.0.0.1:5000`. To generate a secure random development secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Alternatively, run `python -m pytest -q` for tests. Tests use an isolated in-memory SQLite database.

## Windows Application Control

The application uses its bundled standard-library model by default, so startup and prediction do not import scikit-learn, NumPy, or SciPy. The existing scikit-learn model and training pipeline remain available as an optional backend. If Windows Application Control blocks an optional native extension, the application continues with the pure-Python model; do not disable endpoint or application controls.

If the traceback lists an extension such as `_check_build.cp312-win_amd64.pyd` while `python --version` reports Python 3.14, the installed package is for a different Python ABI. Create a fresh environment with Python 3.12 and reinstall `requirements.txt`; do not copy `site-packages` between Python versions. If the fresh installation still reports that Application Control blocked a `.pyd` file, only the device administrator can resolve that policy block.

## Database and migrations

SQLite is the default (`sqlite:///mailguard.db`). The local startup sequence runs migrations explicitly. Configure:

- `DATABASE_URL`: SQLAlchemy URL for the desired database
- `AUTO_CREATE_DB`: leave `false` when using migrations
- `SECRET_KEY`: required in production
- `APP_ENV=production`: enforces `SECRET_KEY`
- `COOKIE_SECURE=true`: set for HTTPS hosting
- `REGISTRATION_ENABLED=false`: disable public account creation when appropriate

After changing entities, create and review a migration:

```powershell
python -m flask --app wsgi db migrate -m "Describe schema change"
python -m flask --app wsgi db upgrade
```

## Pure-Python training

Train or refresh the default local model using only Python's standard library:

```powershell
python scripts/train_pure_python_model.py
```

The trainer uses `csv`, `collections`, `math`, `re`, and `json`, with no third-party ML imports. It makes a deterministic stratified 80/20 train/test split, learns the vocabulary from training data only, and uses Multinomial Naive Bayes with Laplace smoothing (`alpha=1`). It saves the JSON model and measured held-out accuracy, precision, recall, F1, PR-AUC, confusion matrix, and classification report to `model/pure_python_nb.json`. The bundled file is already trained from `dataset/spam.csv`.

The existing scikit-learn model-comparison trainer remains available in an approved environment:

```powershell
python train_model.py
```

It compares Multinomial Naive Bayes, Logistic Regression, and Linear SVM using a stratified train/validation/test split. TF-IDF is fit inside each model pipeline using training data only. Selection uses validation F1, recall, then precision; the held-out test set is evaluated only after selection. This optional path requires scikit-learn's native dependencies. To prefer the existing scikit-learn artifact at application runtime, set `$env:MAILGUARD_PREFER_SKLEARN = "1"`; if it cannot load, the service uses the JSON fallback.

To use a separately sourced labelled email CSV:

```powershell
python scripts/prepare_dataset.py input.csv --output dataset/processed/email_corpus.csv
python train_model.py dataset/processed/email_corpus.csv
```

The required CSV columns are `label,message`, with `ham` and `spam` labels. Each corpus is trained independently; the SMS and email sets are not silently mixed. No email corpus is bundled. Obtain permission and record the precise source, terms, and attribution before using a third-party email dataset.

The existing UCI SMS Spam Collection can be cited at [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/228/sms+spam+collection). Dataset counts and performance numbers shown by the application are generated from the loaded data and the training run; no README metric is asserted as current.

## API

All JSON prediction endpoints require a CSRF token when called with browser session cookies.

| Method | Endpoint | Access |
| --- | --- | --- |
| `GET` | `/api/health` | Public; reports application and model readiness |
| `POST` | `/api/predict` | Public, rate-limited; JSON `{ "message": "..." }` |
| `POST` | `/api/predict/email` | Public, rate-limited; JSON sender/subject/body |
| `POST` | `/api/predict/eml` | Public, rate-limited; multipart `.eml` |
| `POST` | `/api/predict/bulk` | Signed-in user; CSV with `message` header |
| `GET` | `/api/dashboard/summary` | Signed-in user |
| `GET` | `/api/dashboard/trends` | Signed-in user |
| `GET` | `/api/history` | Signed-in user; supports search, classification, page |
| `DELETE` | `/api/history/<id>` | Record owner only |
| `DELETE` | `/api/history` | Signed-in user's records |
| `GET` | `/api/model/metrics` | Public stored test metrics |
| `GET` | `/api/model/info` | Public training metadata |

Predictions are advisory. URLs are inspected as text; the app does not fetch links or execute attachments.

## Tests and CI

```powershell
python -m pytest -q
```

GitHub Actions runs the test suite on pushes and pull requests using Python 3.12.

## Deployment

Render uses `wsgi:app`, runs database migrations during build, and starts with:

```text
gunicorn wsgi:app
```

Set a persistent database URL for production workloads. SQLite on an ephemeral deployment filesystem is not a durable multi-instance database. Configure secrets and registration policy in the hosting dashboard; do not commit `.env` or database files.

## Limitations and future work

- A separately licensed and labelled email corpus is required to validate and train email-specific classification.
- The currently bundled artifacts predate the modern pipeline and cannot provide current training metadata. Run the new training command in an approved environment before presenting new metrics.
- The model is advisory; it may produce false positives and false negatives and cannot guarantee safety.
- Sender reputation, DNS, authentication records, and attachment scanning are not performed.

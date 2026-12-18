# <img src="https://img.icons8.com/fluency/48/shield.png" width="32" align="center" /> MailGuard AI

<p align="center">
  <b>Intelligent Spam Detection & Message Analysis Platform</b>
  <br />
  Detect suspicious messages. Understand predictions. Analyze smarter.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-Backend-black?logo=flask" />
  <img src="https://img.shields.io/badge/Machine-Learning-orange" />
  <img src="https://img.shields.io/badge/NLP-TF--IDF-green" />
  <img src="https://img.shields.io/badge/Deployment-Vercel-black?logo=vercel" />
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-tech-stack">Tech Stack</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-installation">Installation</a> •
  <a href="#-api-endpoints">API</a>
</p>

---

## 📌 About The Project

**MailGuard AI** is a machine-learning-powered web application designed to identify suspicious messages and analyze email content.

Built using Python and Flask, the application combines text classification, prediction explanations, bulk message analysis, and user-specific history management in a responsive web interface.

> **Dataset Transparency:** The bundled dataset is the UCI SMS Spam Collection. Email input is supported, but email-specific model performance has not yet been independently validated.

## ✨ Features

<table>
  <tr>
    <td width="50%">
      <h3>🔍 Message Detection</h3>
      Analyze text messages and identify potential spam.
    </td>
    <td width="50%">
      <h3>📧 Email Analysis</h3>
      Inspect email sender, subject, and body.
    </td>
  </tr>
  <tr>
    <td>
      <h3>📂 Bulk Processing</h3>
      Upload CSV files and analyze multiple messages.
    </td>
    <td>
      <h3>🧠 Prediction Explanation</h3>
      Display influential terms and suspicious patterns.
    </td>
  </tr>
  <tr>
    <td>
      <h3>📊 Dashboard Analytics</h3>
      View charts based on actual prediction history.
    </td>
    <td>
      <h3>🕒 Prediction History</h3>
      Manage and export user-specific records.
    </td>
  </tr>
  <tr>
    <td>
      <h3>🔐 Security</h3>
      Password hashing, CSRF protection and rate limiting.
    </td>
    <td>
      <h3>🌙 Responsive UI</h3>
      Light and dark themes with mobile support.
    </td>
  </tr>
</table>

## 🛠️ Tech Stack

<p><b>Backend</b></p>
<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" />
</p>

<p><b>Frontend</b></p>
<p>
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white" />
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white" />
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" />
</p>

<p><b>Machine Learning & Data Processing</b></p>
<p>
  <img src="https://img.shields.io/badge/Scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" />
  <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white" />
</p>

<p><b>Database & Tools</b></p>
<p>
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white" />
  <img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" />
  <img src="https://img.shields.io/badge/Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white" />
</p>

## 🏗️ Architecture

```mermaid
flowchart TD
    A[User] --> B[Web Interface]
    B --> C[Flask Backend]
    C --> D[Authentication]
    C --> E[Prediction API]
    E --> F[Prediction Service]
    F --> G[ML Classification]
    F --> H[Explanation Indicators]
    E --> I[Prediction History]
    I --> J[(SQL Database)]
    C --> K[Dashboard API]
    K --> L[Analytics Charts]
```

## 🧠 Machine Learning

MailGuard AI supports two classification approaches.

| Component | Description |
|---|---|
| TF-IDF | Converts text into numerical features |
| Multinomial Naive Bayes | Probabilistic text classification |
| Logistic Regression | Optional model comparison |
| Linear SVM | Optional model comparison |
| Pure Python Naive Bayes | Standard-library fallback model |

The optional Scikit-learn training pipeline compares classifiers using validation metrics before evaluating the selected model on a held-out test set.

## 📚 Dataset

**UCI SMS Spam Collection**

- Ham: Legitimate messages
- Spam: Unwanted messages

Dataset: [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)

> The bundled corpus contains SMS messages, not a dedicated email dataset. Email-specific performance requires separate validation.

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/KamaleshTech/Email_Spam_Classifier.git
cd Email_Spam_Classifier
```

### 2. Create virtual environment

```powershell
py -3.12 -m venv .venv
```

### 3. Activate environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure environment

Create a `.env` file using `.env.example` as a reference.

Set a secure local secret:

```powershell
$env:SECRET_KEY = "your-secure-random-secret"
```

### 6. Initialize database

```bash
python -m flask --app wsgi db upgrade
```

### 7. Run the application

```bash
python app.py
```

Open: `http://127.0.0.1:5000`

## 🔗 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Application health |
| POST | `/api/predict` | Text classification |
| POST | `/api/predict/email` | Email analysis |
| POST | `/api/predict/eml` | EML file analysis |
| POST | `/api/predict/bulk` | Bulk CSV analysis |
| GET | `/api/dashboard/summary` | Dashboard summary |
| GET | `/api/dashboard/trends` | Prediction trends |
| GET | `/api/history` | Prediction history |
| DELETE | `/api/history/<id>` | Delete a history record |
| GET | `/api/model/info` | Model information |
| GET | `/api/model/metrics` | Model evaluation metrics |

**Note:** Authentication and CSRF requirements apply to protected endpoints and browser-session requests.

## 🧪 Testing

```bash
python -m pytest -q
```

The project includes automated tests and GitHub Actions CI using Python 3.12.

## 🚀 Deployment

The project has been deployed using **Vercel**.

Production deployment requires:
- Secure environment variables.
- HTTPS configuration.
- A persistent database for permanent user history.
- Appropriate production registration and security settings.

## 🔮 Future Improvements

- Dedicated email spam dataset and validation.
- Improved classification and model evaluation.
- Sender reputation analysis.
- Email authentication checks.
- Persistent production database.
- Enhanced analytics and reporting.

---

## 👨‍💻 Author

<p align="center">
  <b>Kamalesh S</b>
  <br />
  B.E. Computer Science and Engineering
  <br /><br />
  <a href="https://github.com/KamaleshTech">
    <img src="https://img.shields.io/badge/GitHub-KamaleshTech-181717?style=for-the-badge&logo=github" />
  </a>
</p>

<p align="center">
  <i>Built with Python, Machine Learning and curiosity.</i>
</p>

---

<p align="center">
  ⭐ If you find this project interesting, consider starring the repository!
</p>

# 📧 Email Spam Classifier

<p align="center">
  <b>AI-Powered Spam Detection using NLP & Machine Learning</b>
</p>

<p align="center">
  A real-time web application that classifies messages as 
  <b>SPAM</b> or <b>HAM</b> using Natural Language Processing and Machine Learning.
</p>

<p align="center">

![Python](https://img.shields.io/badge/Python-3.x-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-Web%20App-black?style=flat-square&logo=flask)
![Scikit Learn](https://img.shields.io/badge/Scikit--Learn-Machine%20Learning-orange?style=flat-square&logo=scikit-learn)
![NLP](https://img.shields.io/badge/NLP-NLTK-green?style=flat-square)
![Accuracy](https://img.shields.io/badge/SVM%20Accuracy-97.97%25-success?style=flat-square)

</p>

---

## 📌 About

**Email Spam Classifier** is a Machine Learning project that automatically identifies whether a message is **SPAM** or **HAM (Legitimate)**.

The system uses **Natural Language Processing (NLP)** for text preprocessing and **TF-IDF** for feature extraction. Three Machine Learning algorithms are trained and compared:

- Naive Bayes
- Logistic Regression
- Support Vector Machine (SVM)

Among the evaluated models, **SVM achieved the highest accuracy** and was selected as the final prediction model.

The trained model is integrated with a **Flask web application** for real-time message classification.

---

## ✨ Features

- 🔍 **Spam Detection** — Classifies messages as SPAM or HAM
- 🧠 **NLP Processing** — Cleans and preprocesses message content
- 📊 **TF-IDF Feature Extraction** — Converts text into numerical features
- 🤖 **Multiple ML Models** — Naive Bayes, Logistic Regression and SVM
- ⚡ **Real-Time Prediction** — Instant classification through the web interface
- 📈 **Model Evaluation** — Accuracy, precision, recall and F1-score
- 🔑 **Spam Keyword Visualization** — Displays important spam-indicating keywords
- 🌐 **Flask Web Interface** — Simple and user-friendly browser application

---

## 📊 Model Performance

| Model | Accuracy | Spam Precision |
|:---|---:|---:|
| Naive Bayes | 96.13% | 100.00% |
| Logistic Regression | 95.16% | 100.00% |
| 🏆 **SVM** | **97.97%** | **99.11%** |

### 🏆 Best Model — SVM

- **Accuracy:** 97.97%
- **Spam Precision:** 99.11%
- **Spam Recall:** 85%

The SVM model achieved the highest accuracy among the three evaluated models and was selected for final predictions.

---

## 🛠️ Technologies

**Programming:** Python

**Machine Learning:** Scikit-learn, Naive Bayes, Logistic Regression, SVM

**NLP:** NLTK, Porter Stemmer, Stopword Removal

**Data Processing:** Pandas, NumPy

**Feature Extraction:** TF-IDF

**Visualization:** Matplotlib

**Web:** Flask, HTML, CSS, JavaScript

**Model Storage:** Joblib

---

## 📚 Dataset

**UCI SMS Spam Collection Dataset**

| Dataset Information | Value |
|:---|---:|
| Original Messages | 5,572 |
| After Duplicate Removal | 5,169 |
| Ham Messages | 4,516 |
| Spam Messages | 653 |
| Training Samples | 4,135 |
| Testing Samples | 1,034 |
| TF-IDF Features | 7,983 |

> **Note:** Although the project is titled *Email Spam Classifier*, the current implementation is trained and evaluated using the **SMS Spam Collection dataset**.

---

## 🔄 Workflow

```text
Dataset
   ↓
Data Cleaning
   ↓
NLP Preprocessing
   ↓
TF-IDF Feature Extraction
   ↓
Train & Test Split
   ↓
Naive Bayes ─┐
             ├── Model Evaluation
Logistic  ───┤
Regression   │
             │
SVM ─────────┘
   ↓
Best Model: SVM
   ↓
Flask Web Application
   ↓
SPAM / HAM Prediction
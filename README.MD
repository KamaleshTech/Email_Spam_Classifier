# Email Spam Classifier

## Project Description

Email Spam Classifier is a Machine Learning-based application that automatically
classifies messages as Spam or Ham (legitimate).

The system analyzes email/message content using Natural Language Processing (NLP)
techniques and supervised Machine Learning algorithms. It learns patterns from
labeled messages and predicts whether a new message is spam or legitimate.

---

## Features

- Detects spam and legitimate (ham) messages
- NLP-based text preprocessing
- TF-IDF feature extraction
- Uses multiple Machine Learning algorithms
- Real-time message classification
- High accuracy and precision
- Important spam-indicating keyword visualization
- Web-based interface using Flask

---

## Technologies Used

### Programming Language

- Python

### Libraries

- Pandas - Data handling
- NumPy - Numerical operations
- Scikit-learn - Machine Learning and evaluation
- NLTK - Natural Language Processing
- Matplotlib - Data visualization
- Joblib - Model saving and loading
- Flask - Web application

### Machine Learning Algorithms

- Naive Bayes
- Logistic Regression
- Support Vector Machine (SVM)

---

## Dataset

The project uses the UCI SMS Spam Collection dataset.

The dataset contains messages labeled as:

- ham - Legitimate message
- spam - Spam message

### Dataset Statistics

- Original messages: 5572
- Messages after duplicate removal: 5169
- Ham messages: 4516
- Spam messages: 653

---

## Machine Learning Workflow

```text
Dataset
   |
   v
Data Cleaning
   |
   v
NLP Text Preprocessing
   |
   v
TF-IDF Feature Extraction
   |
   v
Train / Test Split
   |
   +-------------------+
   |         |         |
   v         v         v
Naive     Logistic    SVM
Bayes     Regression
   |         |         |
   +---------+---------+
             |
             v
       Model Evaluation
             |
             v
       Best Model - SVM
             |
             v
      Real-Time Prediction
             |
             v
        Spam / Ham
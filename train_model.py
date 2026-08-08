import pandas as pd
import re
import nltk

from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split

from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC

from sklearn.metrics import accuracy_score, precision_score, classification_report


# ============================================================
# STEP 1 - Download NLTK Stopwords
# ============================================================

nltk.download("stopwords")


# ============================================================
# STEP 2 - Load Dataset
# ============================================================

df = pd.read_csv(
    "dataset/spam.csv",
    encoding="latin-1"
)


# ============================================================
# STEP 3 - Data Cleaning
# ============================================================

# Keep only required columns
df = df[["v1", "v2"]]

# Rename columns
df.columns = ["label", "message"]

# Remove duplicate messages
df = df.drop_duplicates()

print("Dataset Shape After Cleaning:")
print(df.shape)

print("\nClass Distribution:")
print(df["label"].value_counts())


# ============================================================
# STEP 4 - NLP Text Preprocessing
# ============================================================

stop_words = set(stopwords.words("english"))
stemmer = PorterStemmer()


def preprocess_text(text):

    # Convert text to lowercase
    text = text.lower()

    # Remove special characters
    text = re.sub(r"[^a-zA-Z0-9\s]", "", text)

    # Split text into words
    words = text.split()

    # Remove stopwords and apply stemming
    words = [
        stemmer.stem(word)
        for word in words
        if word not in stop_words
    ]

    # Join words
    return " ".join(words)


# Apply preprocessing
df["clean_message"] = df["message"].apply(preprocess_text)


print("\nOriginal vs Cleaned Messages:\n")

for i in range(3):
    print("Original :", df.iloc[i]["message"])
    print("Cleaned  :", df.iloc[i]["clean_message"])
    print("-" * 80)


# ============================================================
# STEP 5 - TF-IDF Feature Extraction
# ============================================================

vectorizer = TfidfVectorizer()

X = vectorizer.fit_transform(df["clean_message"])

y = df["label"]


print("\nTF-IDF Feature Matrix Shape:")
print(X.shape)

print("\nNumber of Features:")
print(len(vectorizer.get_feature_names_out()))


# ============================================================
# STEP 6 - Train/Test Split
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


print("\nTraining Samples:", X_train.shape[0])
print("Testing Samples :", X_test.shape[0])


# ============================================================
# STEP 7 - Naive Bayes
# ============================================================

nb_model = MultinomialNB()

nb_model.fit(X_train, y_train)

nb_prediction = nb_model.predict(X_test)

nb_accuracy = accuracy_score(
    y_test,
    nb_prediction
)

nb_precision = precision_score(
    y_test,
    nb_prediction,
    pos_label="spam"
)


print("\n==============================")
print("       NAIVE BAYES")
print("==============================")

print("Accuracy :", nb_accuracy)
print("Precision:", nb_precision)

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        nb_prediction
    )
)


# ============================================================
# STEP 8 - Logistic Regression
# ============================================================

lr_model = LogisticRegression(
    max_iter=1000
)

lr_model.fit(
    X_train,
    y_train
)

lr_prediction = lr_model.predict(X_test)

lr_accuracy = accuracy_score(
    y_test,
    lr_prediction
)

lr_precision = precision_score(
    y_test,
    lr_prediction,
    pos_label="spam"
)


print("\n==============================")
print("     LOGISTIC REGRESSION")
print("==============================")

print("Accuracy :", lr_accuracy)
print("Precision:", lr_precision)

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        lr_prediction
    )
)


# ============================================================
# STEP 9 - Support Vector Machine
# ============================================================

svm_model = SVC(
    kernel="linear"
)

svm_model.fit(
    X_train,
    y_train
)

svm_prediction = svm_model.predict(X_test)

svm_accuracy = accuracy_score(
    y_test,
    svm_prediction
)

svm_precision = precision_score(
    y_test,
    svm_prediction,
    pos_label="spam"
)


print("\n==============================")
print("   SUPPORT VECTOR MACHINE")
print("==============================")

print("Accuracy :", svm_accuracy)
print("Precision:", svm_precision)

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        svm_prediction
    )
)


# ============================================================
# STEP 10 - Model Comparison
# ============================================================

print("\n\n======================================")
print("          MODEL COMPARISON")
print("======================================")

print(
    f"Naive Bayes          Accuracy: {nb_accuracy:.4f} "
    f"Precision: {nb_precision:.4f}"
)

print(
    f"Logistic Regression   Accuracy: {lr_accuracy:.4f} "
    f"Precision: {lr_precision:.4f}"
)

print(
    f"SVM                   Accuracy: {svm_accuracy:.4f} "
    f"Precision: {svm_precision:.4f}"
)
import os
import joblib

# Create model folder if it doesn't exist
os.makedirs("model", exist_ok=True)

# Save the trained SVM model
joblib.dump(svm_model, "model/spam_classifier.pkl")

# Save the TF-IDF vectorizer
joblib.dump(vectorizer, "model/tfidf_vectorizer.pkl")

print("\nBest model (SVM) saved successfully!")
print("Model file: model/spam_classifier.pkl")
print("Vectorizer file: model/tfidf_vectorizer.pkl")
# ============================================================
# STEP 9 - Important Spam-Indicating Keywords
# ============================================================

import matplotlib.pyplot as plt
import numpy as np

# Get feature names from TF-IDF
feature_names = vectorizer.get_feature_names_out()

# Convert SVM coefficients from sparse matrix to normal array
coefficients = svm_model.coef_.toarray().ravel()

# Get top 15 spam-indicating features
top_indices = np.argsort(coefficients)[-15:][::-1]

top_words = feature_names[top_indices]
top_scores = coefficients[top_indices]

# Create visualization
plt.figure(figsize=(10, 6))

plt.bar(top_words, top_scores)

plt.title("Important Spam-Indicating Keywords")
plt.xlabel("Keywords")
plt.ylabel("SVM Importance Score")

plt.xticks(rotation=45)

plt.tight_layout()

# Save visualization
plt.savefig("spam_keywords.png", dpi=300)

plt.show()

print("\nImportant spam keyword visualization saved as: spam_keywords.png")

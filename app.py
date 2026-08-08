from flask import Flask, render_template, request
import joblib

app = Flask(__name__)

# Load trained SVM model
model = joblib.load("model/spam_classifier.pkl")

# Load TF-IDF vectorizer
vectorizer = joblib.load("model/tfidf_vectorizer.pkl")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():

    message = request.form["message"]

    # Convert message into TF-IDF features
    message_vector = vectorizer.transform([message])

    # Predict using SVM
    prediction = model.predict(message_vector)[0]

    if prediction == "spam":
        result = "SPAM"
        description = "This message may be unwanted or malicious."
    else:
        result = "HAM"
        description = "This message appears to be legitimate."

    return render_template(
        "index.html",
        result=result,
        description=description,
        message=message
    )


if __name__ == "__main__":
    app.run(debug=True)
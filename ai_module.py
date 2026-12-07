
from transformers import pipeline

print("Loading sentiment analysis model...")

classifier = pipeline(
    "sentiment-analysis",
    model="distilbert/distilbert-base-uncased-finetuned-sst-2-english"
)


def analyze_sentiment(text):
    result = classifier(text)[0]

    return {
        "sentiment": result["label"],
        "confidence": round(result["score"] * 100, 2)
    }

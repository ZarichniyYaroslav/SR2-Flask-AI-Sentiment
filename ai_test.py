
from transformers import pipeline

print("Loading AI model...")

classifier = pipeline(
    "sentiment-analysis",
    model="distilbert/distilbert-base-uncased-finetuned-sst-2-english"
)

texts = [
    "I really love this application. It is very useful!",
    "This application is terrible. I hate it."
]

results = classifier(texts)

for text, result in zip(texts, results):
    print("\nText:", text)
    print("Sentiment:", result["label"])
    print("Confidence:", round(result["score"] * 100, 2), "%")

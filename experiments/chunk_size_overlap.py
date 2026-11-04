text = "AI is important. Machine Learning is part of AI. Deep Learning is part of Machine Learning."

chunk_size = 50
overlap = 10

start = 0

while start < len(text):
    end = start + chunk_size
    chunk = text[start:end]

    print("\nChunk:")
    print(chunk)

    start += chunk_size - overlap
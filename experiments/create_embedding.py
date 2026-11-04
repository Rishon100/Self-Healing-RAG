from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

text = "Machine Learning allows computers to learn from data."

embedding = model.encode(text)

print("Original text:")
print(text)

print("\nEmbedding:")
print(embedding)

print("\nNumber of values:")
print(len(embedding))
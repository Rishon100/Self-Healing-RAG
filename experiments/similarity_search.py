
from sentence_transformers import SentenceTransformer, util

# Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Our document chunks
chunks = [
    "Artificial Intelligence creates machines that perform tasks requiring human intelligence.",
    "Machine Learning allows computers to learn patterns from data.",
    "Supervised Learning uses labeled training data.",
    "Unsupervised Learning finds patterns without labeled examples."
]

# The user's question
question = "What is Supervised Learning?"

# Convert the question and chunks into embeddings
question_embedding = model.encode(question, convert_to_tensor=True)
chunk_embeddings = model.encode(chunks, convert_to_tensor=True)

# Calculate similarity scores
scores = util.cos_sim(question_embedding, chunk_embeddings)[0]

# Display chunks from most similar to least similar
results = sorted(
    zip(chunks, scores.tolist()),
    key=lambda item: item[1],
    reverse=True
)

for chunk, score in results:
    print(f"\nSimilarity: {score:.4f}")
    print(chunk)

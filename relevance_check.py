
import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the embedding model
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Connect to our existing cosine collection
db_client = chromadb.PersistentClient(path="./chroma_db")
collection = db_client.get_collection(name="my_documents_cosine")

# 3. Ask a question
question = input("Ask a question about your AI notes: ")

# 4. Convert the question into an embedding
question_embedding = embedding_model.encode(question).tolist()

# 5. Retrieve the four closest chunks
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=4
)

documents = results["documents"][0]
distances = results["distances"][0]

# 6. Set a starting relevance threshold
threshold = 0.40
relevant_chunks = []

print("\nRetrieval results:")

for document, distance in zip(documents, distances):
    print(f"\nCosine distance: {distance:.4f}")
    print(document)

    if distance <= threshold:
        relevant_chunks.append(document)

# 7. Check retrieval quality
print("\nRelevance check:")

if relevant_chunks:
    print(f"Relevant chunks found: {len(relevant_chunks)}")
    print("Retrieval passed.")
else:
    print("No chunks passed the relevance threshold.")
    print("Retrieval failed. A retry may be needed.")

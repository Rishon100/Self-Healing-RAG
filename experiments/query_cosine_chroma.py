
import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Connect to our database
client = chromadb.PersistentClient(path="./chroma_db")

# 3. Open the cosine collection
collection = client.get_collection(name="my_documents_cosine")

# 4. Ask a question
question = "What is Supervised Learning?"

# 5. Convert the question into an embedding
question_embedding = model.encode(question).tolist()

# 6. Retrieve the 2 closest chunks
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=2
)

# 7. Display the results
print("Question:", question)
print("\nRetrieved chunks:")

for document, distance in zip(
    results["documents"][0],
    results["distances"][0]
):
    print(f"\nCosine distance: {distance:.4f}")
    print(document)

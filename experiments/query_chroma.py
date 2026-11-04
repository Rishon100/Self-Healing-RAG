
import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Connect to our existing database
client = chromadb.PersistentClient(path="./chroma_db")

# 3. Open our existing collection
collection = client.get_collection(name="my_documents")

# 4. Ask a question
question = "What is Supervised Learning?"

# 5. Convert the question into an embedding
question_embedding = model.encode(question).tolist()

# 6. Search for the 2 most relevant chunks
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=2
)

# 7. Display the retrieved chunks
print("Question:", question)
print("\nRetrieved chunks:")

for document in results["documents"][0]:
    print("-", document)


import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Connect to our database
client = chromadb.PersistentClient(path="./chroma_db")

# 3. Open both collections
l2_collection = client.get_collection(name="my_documents")
cosine_collection = client.get_collection(name="my_documents_cosine")

# 4. Use the same question for both methods
question = "What is Supervised Learning?"

question_embedding = model.encode(question).tolist()

# 5. Search each collection
for name, collection in [
    ("Squared L2 Distance", l2_collection),
    ("Cosine Distance", cosine_collection)
]:
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=4
    )

    print(f"\n--- {name} ---")

    for document, distance in zip(
        results["documents"][0],
        results["distances"][0]
    ):
        print(f"\nDistance: {distance:.4f}")
        print(document)

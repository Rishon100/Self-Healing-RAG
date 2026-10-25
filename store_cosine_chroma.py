
import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Read our document
with open("ai_notes.txt", "r", encoding="utf-8") as file:
    text = file.read()

# 3. Split the document into chunks
chunks = text.strip().split("\n\n")

# 4. Connect to the existing database
client = chromadb.PersistentClient(path="./chroma_db")

# 5. Create a separate cosine-distance collection
collection = client.get_or_create_collection(
    name="my_documents_cosine",
    configuration={"hnsw": {"space": "cosine"}}
)

# 6. Generate embeddings
embeddings = model.encode(chunks).tolist()

# 7. Store the chunks and their embeddings
collection.upsert(
    ids=[f"ai_notes_{i}" for i in range(len(chunks))],
    documents=chunks,
    embeddings=embeddings,
    metadatas=[
        {"filename": "ai_notes.txt", "chunk_number": i + 1}
        for i in range(len(chunks))
    ]
)

print("Cosine collection ready!")
print("Collection:", collection.name)
print("Total chunks:", collection.count())


import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Read our document
with open("ai_notes.txt", "r", encoding="utf-8") as file:
    text = file.read()

# 3. Split the document into chunks
chunks = text.strip().split("\n\n")

# 4. Create or open our persistent database
client = chromadb.PersistentClient(path="./chroma_db")

# 5. Create or open the collection
collection = client.get_or_create_collection(
    name="my_documents"
)

# 6. Generate embeddings for all chunks
embeddings = model.encode(chunks).tolist()

# 7. Store chunks, embeddings, and metadata
collection.add(
    ids=[f"ai_notes_{i}" for i in range(len(chunks))],
    documents=chunks,
    embeddings=embeddings,
    metadatas=[
        {"filename": "ai_notes.txt", "chunk_number": i + 1}
        for i in range(len(chunks))
    ]
)

print("Chunks stored successfully!")
print("Total chunks:", collection.count())

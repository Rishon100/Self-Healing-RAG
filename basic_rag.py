
import chromadb
from sentence_transformers import SentenceTransformer
from google import genai
from dotenv import load_dotenv
import os

# 1. Load the API key
load_dotenv()
client_ai = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# 2. Load the embedding model
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# 3. Connect to ChromaDB
db_client = chromadb.PersistentClient(path="./chroma_db")
collection = db_client.get_collection(name="my_documents_cosine")

# 4. Ask a question
question = input("Ask a question about your AI notes: ")

# 5. Convert the question into an embedding
question_embedding = embedding_model.encode(question).tolist()

# 6. Retrieve the 2 most relevant chunks
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=4
)

retrieved_chunks = results["documents"][0]
context = "\n\n".join(retrieved_chunks)

# 7. Ask Gemini to answer using the retrieved context
prompt = f"""
Answer the question using the context below.

If the answer is not available in the context, say:
"I couldn't find that information in the provided notes."

Context:
{context}

Question:
{question}
"""

response = client_ai.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt
)

# 8. Display the result
print("\nRetrieved context:")
print(context)

print("\nAnswer:")
print(response.text)

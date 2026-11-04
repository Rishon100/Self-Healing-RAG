# Self-Healing RAG

A document question-answering application built with Retrieval-Augmented Generation (RAG). It attempts to improve retrieval when relevant information is not found and checks whether generated answers are supported by retrieved context.

Users can upload PDF or TXT documents, ask questions about them, and receive answers generated using Google Gemini.

## Architecture

The application has three main parts:

- **Frontend:** React and Vite provide the document upload and chat interface.
- **Backend:** FastAPI handles document processing, retrieval, query rewriting, answer generation, and verification.
- **External services:** ChromaDB stores document chunks and embeddings. Google Gemini generates answers, rewrites queries, and checks answer support.

![Self-Healing RAG Architecture](images/Architecture.png)

### Question-answering workflow

1. **User asks a question:** The frontend sends the question and its chat ID to the backend.
2. **Retrieve relevant chunks:** The question is converted into an embedding using `all-MiniLM-L6-v2`. ChromaDB returns the four nearest chunks for that chat.
3. **Check retrieval relevance:** Retrieved chunks are accepted when their cosine distance is at or below the configured threshold (`0.50`).
4. **Rewrite and retry once:** If no chunks pass the threshold, Gemini rewrites the question into a search query. The backend performs retrieval again.
5. **Generate an answer:** If relevant chunks are found, Gemini generates an answer using those chunks as context.
6. **Verify the answer:** Gemini checks whether the generated answer is supported by the retrieved context.
7. **Correct and re-verify once:** If the initial answer is not supported, Gemini attempts one correction. The corrected answer is checked once more.
8. **Return the result:** A verified answer is returned. If verification still fails, the backend returns a failure message instead of an unverified answer.

The retries are bounded: retrieval is retried once, and answer correction and re-verification are attempted once.

## Features

- Upload PDF and TXT documents.
- Extract text from documents and split it into overlapping chunks.
- Generate 384-dimensional embeddings using `all-MiniLM-L6-v2`.
- Store document chunks, embeddings, and metadata in ChromaDB.
- Keep document retrieval isolated by chat ID.
- Filter retrieved chunks using a cosine-distance threshold.
- Rewrite the search query and retry retrieval when needed.
- Generate context-grounded answers with Gemini.
- Verify generated answers and attempt one correction.
- Delete an individual document or all documents associated with a chat.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Backend API | Python, FastAPI |
| Embedding model | Sentence Transformers — `all-MiniLM-L6-v2` |
| Vector database | ChromaDB |
| LLM | Google Gemini API — `gemini-2.5-flash` |
| PDF extraction | pypdf |

## Project Structure

```text
Self-Healing-RAG/
├── main.py                  # FastAPI endpoints and document processing
├── self_healing_rag.py      # Retrieval, rewriting, generation, verification
├── requirements.txt         # Python dependencies
├── README.md
├── .gitignore
├── images/
│   └── architecture.png     # Architecture diagram
├── frontend/                # React + Vite application
└── experiments/              # Learning and prototype scripts
```

The local `.env` file and `chroma_db/` directory are not committed to GitHub.

## Getting Started

### Prerequisites

- Python 3.12
- Node.js and npm
- A Google Gemini API key

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Self-Healing-RAG
```

### 2. Set up the backend

Create and activate a virtual environment:

```powershell
python -m venv .venv312
.\.venv312\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```text
GEMINI_API_KEY=your_gemini_api_key
```

Start the backend:

```bash
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### 3. Set up the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173`.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Check whether the backend is running |
| `POST` | `/upload` | Upload a PDF or TXT document for a chat |
| `POST` | `/ask` | Ask a question using documents in a chat |
| `DELETE` | `/chats/{chat_id}/documents/{document_id}` | Delete one document from a chat |
| `DELETE` | `/chats/{chat_id}/documents` | Delete all documents associated with a chat |

## Experiments

The `experiments/` directory contains scripts created while learning and testing:

- Text extraction and chunking
- Embedding generation
- Similarity search
- ChromaDB storage and retrieval
- L2 versus cosine distance
- Basic RAG and relevance filtering

These scripts are learning experiments and are separate from the main application pipeline.

## Limitations

- Retrieval depends on the embedding model, chunking strategy, and relevance threshold.
- LLM-based verification is not a guarantee of factual correctness.
- The application supports PDF and TXT files; scanned PDFs may not yield extractable text.
- ChromaDB is stored locally and is not configured as a hosted database.
- Gemini API quotas, network availability, and service errors can affect responses.
- The system performs only one retrieval retry and one answer correction attempt.


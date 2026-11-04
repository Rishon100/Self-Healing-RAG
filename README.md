# Self-Healing RAG

A Retrieval-Augmented Generation (RAG) application that attempts to improve retrieval quality and verify generated answers using a retry-and-correction workflow.

## Project Overview

The application allows users to upload PDF or TXT documents and ask questions about their contents.

The pipeline:
1. Extracts text and splits it into overlapping chunks.
2. Generates embeddings using `all-MiniLM-L6-v2`.
3. Stores chunks and metadata in ChromaDB.
4. Retrieves relevant chunks for a user's question.
5. Rewrites the query and retries retrieval if no chunks pass the relevance threshold.
6. Generates an answer using Gemini.
7. Checks whether the answer is supported by the retrieved context.
8. Attempts one correction and verification if the initial answer fails verification.

## Tech Stack

- Python, FastAPI
- React, Vite
- ChromaDB
- Sentence Transformers
- Google Gemini API
- PyPDF

## Project Structure

```text
Self-Healing-RAG/
├── main.py
├── self_healing_rag.py
├── requirements.txt
├── README.md
├── frontend/
├── experiments/
└── .gitignore
```

## Setup

### Backend

1. Create and activate a Python virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root:

   ```text
   GEMINI_API_KEY=your_api_key_here
   ```

4. Start the backend:

   ```bash
   uvicorn main:app --reload
   ```

### Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

## Current Limitations

- Retrieval quality depends on the embedding model, chunking strategy, and relevance threshold.
- Answer verification is performed by an LLM and is not a guarantee of factual correctness.
- The application currently supports PDF and TXT uploads.
- The vector database is stored locally.
- Gemini API availability and quotas may affect response generation.

## Experiments

The `experiments/` folder contains scripts used while learning and testing embeddings, chunking, similarity search, ChromaDB, and the initial RAG pipeline.


from io import BytesIO
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pypdf import PdfReader

from self_healing_rag import (
    answer_question,
    GeminiTemporarilyUnavailable,
    embedding_model,
    collection,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QuestionRequest(BaseModel):
    question: str
    chat_id: str


def split_into_chunks(text: str, chunk_size: int = 800,
                      overlap: int = 120) -> list[str]:
    """Split text into overlapping chunks."""
    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


@app.get("/")
def home():
    return {"message": "Self-Healing RAG backend is running!"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...), chat_id: str = Form(...),):
    filename = file.filename or "uploaded_document"
    extension = filename.lower().rsplit(".", 1)[-1]

    if extension not in {"txt", "pdf"}:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported.",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty.",
        )

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File size must be 10 MB or less.",
        )

    try:
        if extension == "txt":
            text = content.decode("utf-8-sig")
        else:
            reader = PdfReader(BytesIO(content))
            text = "\n".join(
                page.extract_text() or "" for page in reader.pages
            )
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Could not read this file. Please check its format.",
        ) from error

    chunks = split_into_chunks(text)

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No readable text was found in the document.",
        )

    document_id = str(uuid4())

    try:
        embeddings = embedding_model.encode(chunks).tolist()

        collection.upsert(
            ids=[
                f"{document_id}_{index}"
                for index in range(len(chunks))
            ],
            documents=chunks,
            embeddings=embeddings,
            metadatas=[
                {
                    "document_id": document_id,
                    "chat_id": chat_id,
                    "file_name": filename,
                    "chunk_index": index,
                }
                for index in range(len(chunks))
            ],
        )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Document processing or storage failed.",
        ) from error

    return {
        "message": "Document uploaded and stored successfully.",
        "document_id": document_id,
        "file_name": filename,
        "chunks_stored": len(chunks),
    }


@app.delete("/chats/{chat_id}/documents/{document_id}")
def delete_document(chat_id: str, document_id: str):
    """Delete one document and its chunks from a specific chat."""

    try:
        results = collection.get(
            where={
                "$and": [
                    {"chat_id": chat_id},
                    {"document_id": document_id},
                ]
            },
            include=["metadatas"],
        )

        chunk_ids = results["ids"]

        if not chunk_ids:
            raise HTTPException(
                status_code=404,
                detail="Document not found in this chat.",
            )

        collection.delete(ids=chunk_ids)

        return {
            "message": "Document deleted successfully.",
            "document_id": document_id,
            "chunks_deleted": len(chunk_ids),
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Could not delete the document.",
        ) from error


@app.delete("/chats/{chat_id}/documents")
def delete_chat_documents(chat_id: str):
    """Delete all documents and chunks belonging to one chat."""

    try:
        results = collection.get(
            where={"chat_id": chat_id},
            include=["metadatas"],
        )

        chunk_ids = results["ids"]
        metadatas = results["metadatas"] or []

        if not chunk_ids:
            return {
                "message": "No documents found in this chat.",
                "documents_deleted": 0,
                "chunks_deleted": 0,
            }

        document_ids = {
            metadata["document_id"]
            for metadata in metadatas
            if metadata and "document_id" in metadata
        }

        collection.delete(ids=chunk_ids)

        return {
            "message": "Chat documents deleted successfully.",
            "documents_deleted": len(document_ids),
            "chunks_deleted": len(chunk_ids),
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Could not delete chat documents.",
        ) from error

@app.post("/ask")
def ask_question(request: QuestionRequest):
    try:
        return answer_question(
            request.question,
            request.chat_id,
        )
    except GeminiTemporarilyUnavailable as error:
        return {
            "answer": None,
            "verified": False,
            "message": str(error),
        }

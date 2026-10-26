from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from self_healing_rag import answer_question

from self_healing_rag import (
    answer_question,
    GeminiTemporarilyUnavailable,
)
app = FastAPI()

# Allow the React frontend to communicate with FastAPI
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


@app.get("/")
def home():
    return {"message": "Self-Healing RAG backend is running!"}


@app.post("/ask")
def ask_question(request: QuestionRequest):
    try:
        return answer_question(request.question)

    except GeminiTemporarilyUnavailable as error:
        return {
            "answer": None,
            "verified": False,
            "message": str(error),
        }

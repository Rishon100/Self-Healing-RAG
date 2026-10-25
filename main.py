from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class QuestionRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return {"message": "Self-Healing RAG backend is running!"}


@app.post("/ask")
def ask_question(request: QuestionRequest):
    return {
        "question_received": request.question,
        "message": "Your question reached the backend successfully!"
    }
    
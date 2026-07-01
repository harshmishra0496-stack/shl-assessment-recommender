from fastapi import FastAPI

from app.agent import answer
from app.models import ChatRequest, ChatResponse


app = FastAPI(title="Conversational SHL Assessment Recommender", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    payload = answer([message.model_dump() for message in request.messages])
    return ChatResponse(**payload)

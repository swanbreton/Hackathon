#!/usr/bin/env python3
"""
TechCorp DEV WEB - Backend FastAPI pour interface chat.

Le backend sert l'interface web et joue le rôle de proxy propre entre le navigateur
et le serveur d'inférence choisi par l'équipe INFRA : Ollama, Triton ou serveur maison.
"""

import os
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(APP_DIR, "static")

INFERENCE_BACKEND: Literal["ollama", "triton", "custom"] = os.getenv("INFERENCE_BACKEND", "ollama").lower()  # type: ignore
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3.5:latest")
TRITON_URL = os.getenv("TRITON_URL", "http://localhost:8000")
TRITON_MODEL = os.getenv("TRITON_MODEL", "phi35_financial")
CUSTOM_API_URL = os.getenv("CUSTOM_API_URL", "http://localhost:9000/chat")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "120"))

SYSTEM_PROMPT = (
    "Tu es Phi-3.5-Financial, un assistant spécialisé finance/business pour TechCorp Industries. "
    "Tu réponds clairement, tu expliques tes hypothèses, et tu évites d'inventer des chiffres. "
    "Tu ne donnes pas de conseil financier personnalisé définitif."
)

app = FastAPI(title="TechCorp AI Chat", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    top_p: float = Field(0.9, ge=0.0, le=1.0)
    max_tokens: int = Field(512, ge=32, le=2048)


class ChatResponse(BaseModel):
    answer: str
    backend: str
    model: str


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "backend": INFERENCE_BACKEND,
        "ollama_url": OLLAMA_URL,
        "triton_url": TRITON_URL,
        "custom_api_url": CUSTOM_API_URL,
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    if INFERENCE_BACKEND == "ollama":
        return await call_ollama(payload)
    if INFERENCE_BACKEND == "triton":
        return await call_triton(payload)
    if INFERENCE_BACKEND == "custom":
        return await call_custom_api(payload)
    raise HTTPException(status_code=500, detail=f"Backend non supporté: {INFERENCE_BACKEND}")


async def call_ollama(payload: ChatRequest) -> ChatResponse:
    prompt = f"{SYSTEM_PROMPT}\n\nQuestion utilisateur : {payload.message}\n\nRéponse :"

    body = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": payload.temperature,
            "top_p": payload.top_p,
            "num_predict": payload.max_tokens,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(f"{OLLAMA_URL}/api/generate", json=body)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Ollama indisponible: {exc}") from exc

    answer = data.get("response", "").strip()

    if not answer:
        raise HTTPException(status_code=502, detail="Réponse Ollama vide ou invalide")

    return ChatResponse(answer=answer, backend="ollama", model=OLLAMA_MODEL)  

async def call_triton(payload: ChatRequest) -> ChatResponse:
    # Format attendu par le backend Python Triton fourni dans model_repository/phi35_financial.
    prompt = f"<|system|>\n{SYSTEM_PROMPT}<|end|>\n<|user|>\n{payload.message}<|end|>\n<|assistant|>\n"
    body = {
        "inputs": [
            {
                "name": "text_input",
                "shape": [1, 1],
                "datatype": "BYTES",
                "data": [[prompt]],
            }
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(f"{TRITON_URL}/v2/models/{TRITON_MODEL}/infer", json=body)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Triton indisponible: {exc}") from exc

    outputs = data.get("outputs", [])
    if not outputs:
        raise HTTPException(status_code=502, detail="Réponse Triton vide")
    raw = outputs[0].get("data", [""])[0]
    answer = clean_model_answer(str(raw), prompt)
    return ChatResponse(answer=answer, backend="triton", model=TRITON_MODEL)


async def call_custom_api(payload: ChatRequest) -> ChatResponse:
    body = payload.model_dump()
    body["system_prompt"] = SYSTEM_PROMPT
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(CUSTOM_API_URL, json=body)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"API maison indisponible: {exc}") from exc

    answer = data.get("answer") or data.get("response") or data.get("message")
    if isinstance(answer, dict):
        answer = answer.get("content")
    if not answer:
        raise HTTPException(status_code=502, detail="Réponse API maison vide ou invalide")
    return ChatResponse(answer=str(answer).strip(), backend="custom", model="custom")


def clean_model_answer(text: str, prompt: str) -> str:
    cleaned = text.replace(prompt, "").strip()
    for marker in ["<|assistant|>", "<|end|>", "<|user|>", "<|system|>"]:
        cleaned = cleaned.replace(marker, "")
    return cleaned.strip() or "Le modèle n'a pas retourné de réponse exploitable."

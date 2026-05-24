import os
import re
import uuid
import io
import numpy as np
import faiss
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from youtube_transcript_api import YouTubeTranscriptApi
from pypdf import PdfReader
from docx import Document
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Gemini client
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# In-memory session storage
sessions = {}


# ── Request models ──────────────────────────────────────────────

class VideoRequest(BaseModel):
    url: str


class ChatRequest(BaseModel):
    session_id: str
    question: str


# ── Helper functions ────────────────────────────────────────────

def extract_video_id(url: str) -> str:
    """Extract YouTube video ID from various URL formats."""
    patterns = [
        r'(?:v=|\/videos\/|embed\/|youtu\.be\/|\/v\/|\/e\/|watch\?v=|&v=)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$',
    ]
    for pattern in patterns:
        match = re.search(pattern, url.strip())
        if match:
            return match.group(1)
    raise ValueError("Invalid YouTube URL")


def fetch_transcript(video_id: str) -> str:
    """Fetch transcript using the updated youtube-transcript-api.
    Tries English first, then falls back to any available language."""
    ytt_api = YouTubeTranscriptApi()
    try:
        transcript = ytt_api.fetch(video_id, languages=["en"])
    except Exception:
        transcript_list = ytt_api.list(video_id)
        available = list(transcript_list)
        if not available:
            raise Exception("No transcripts available for this video.")
        transcript = ytt_api.fetch(video_id, languages=[available[0].language_code])
    return " ".join([snippet.text for snippet in transcript])


def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from a PDF file."""
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()


def extract_docx_text(file_bytes: bytes) -> str:
    """Extract text from a DOCX file."""
    doc = Document(io.BytesIO(file_bytes))
    text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
    return text.strip()


def split_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - chunk_overlap
    return [c for c in chunks if c.strip()]


def get_embeddings(texts: list) -> np.ndarray:
    """Get embeddings for a list of texts using Gemini."""
    all_embeddings = []
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=batch,
        )
        for emb in response.embeddings:
            all_embeddings.append(emb.values)
    return np.array(all_embeddings, dtype="float32")


def get_single_embedding(text: str) -> np.ndarray:
    """Get embedding for a single query text."""
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
    )
    return np.array(response.embeddings[0].values, dtype="float32")


def build_session(text: str, source_name: str) -> dict:
    """Common logic: split text, embed, build FAISS index, store session."""
    chunks = split_text(text)
    if not chunks:
        raise HTTPException(status_code=400, detail="Extracted text is empty.")

    embeddings = get_embeddings(chunks)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)

    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        "chunks": chunks,
        "index": index,
        "source": source_name,
    }
    return {"session_id": session_id, "chunks_count": len(chunks), "source": source_name}


# ── API routes ──────────────────────────────────────────────────

@app.post("/api/process-video")
async def process_video(request: VideoRequest):
    try:
        video_id = extract_video_id(request.url)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    try:
        transcript = fetch_transcript(video_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not fetch transcript: {str(e)}")

    try:
        return build_session(transcript, f"YouTube: {video_id}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/process-file")
async def process_file(file: UploadFile = File(...)):
    filename = file.filename or "unknown"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in ("pdf", "docx", "doc", "txt"):
        raise HTTPException(status_code=400, detail="Unsupported file type. Upload a PDF, DOCX, or TXT file.")

    try:
        file_bytes = await file.read()

        if ext == "pdf":
            text = extract_pdf_text(file_bytes)
        elif ext in ("docx", "doc"):
            text = extract_docx_text(file_bytes)
        elif ext == "txt":
            text = file_bytes.decode("utf-8", errors="ignore")
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type.")

        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract any text from the file.")

        return build_session(text, f"File: {filename}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat(request: ChatRequest):
    session = sessions.get(request.session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Please process a source first.",
        )

    try:
        query_embedding = get_single_embedding(request.question).reshape(1, -1)
        k = min(4, len(session["chunks"]))
        _, indices = session["index"].search(query_embedding, k)

        context = "\n\n".join([session["chunks"][i] for i in indices[0]])

        prompt = f"""You are a helpful assistant that answers questions based on the provided context.
Answer ONLY from the provided context.
If the context is insufficient, just say you don't know.

Context:
{context}

Question: {request.question}"""

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
        )

        return {"answer": response.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Serve frontend ──────────────────────────────────────────────

@app.get("/")
async def root():
    return FileResponse("static/index.html")


app.mount("/static", StaticFiles(directory="static"), name="static")

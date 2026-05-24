# OmniChat AI: Multi-Format Document Q&A Assistant

OmniChat AI is a high-performance **Retrieval-Augmented Generation (RAG)** application that allows you to chat with various document sources—specifically **YouTube videos, PDF files, Microsoft Word documents (`.docx`), and Plain Text files (`.txt`)**—in a single, responsive, dark-mode web application.

Using **FastAPI** for an asynchronous backend, **FAISS** for fast local vector searches, and the **Google Gemini AI** SDK (`gemini-3.5-flash` and `gemini-embedding-001`), OmniChat AI provides exact context-bound answers with near-zero latency.

---

## ✨ Features

- **📺 YouTube Transcript Chat:** Paste any YouTube video link, automatically extract the transcript (with multi-language fallback support), and chat with it.
- **📄 Document Upload:** Upload PDF, DOCX, or TXT documents to extract, chunk, embed, and index them.
- **⚡ In-Memory Vector Search:** Leverages Facebook AI Similarity Search (FAISS) to compute vector distances in microseconds, avoiding bulky cloud DB setups.
- **🔒 Hallucination-Free Q&A:** Strictly bounds Gemini's responses to the ingested document content.
- **🌙 GitHub-Inspired Theme:** Beautiful responsive dark-mode UI with dynamic tab switcher, success/error feedback, and auto-scrolling chat history.

---

## 🛠️ Tech Stack

- **Backend:** FastAPI, Uvicorn, Pydantic, Python-Multipart
- **LLM & Embeddings:** Google GenAI SDK (Models: `gemini-3.5-flash`, `gemini-embedding-001`)
- **Vector Index:** FAISS (Facebook AI Similarity Search), NumPy
- **Document Processing:** `youtube-transcript-api`, `pypdf`, `python-docx`
- **Frontend:** HTML5, CSS3 (Vanilla), JavaScript (ES6 Async/Await REST APIs)

---

## 🚀 Getting Started

### 📋 Prerequisites
- Python 3.9+ installed.
- A Google Gemini API Key. You can get one for free at [Google AI Studio](https://aistudio.google.com/).

### 🔧 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone <your-repository-url>
   cd youtube_chatbot
   ```

2. **Set up a virtual environment (optional but recommended):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your Environment Variables:**
   Create a file named `.env` in the root directory and add your Gemini API Key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

5. **Start the Application:**
   ```bash
   python -m uvicorn main:app --reload --port 8000
   ```

6. **Open the Web UI:**
   Navigate to `http://localhost:8000` in your web browser.

---

## 📐 Architecture: RAG Workflow

1. **Text Extraction:** Ingests captions from YouTube videos or text files via specialized libraries (`pypdf`, `python-docx`).
2. **Dynamic Chunking:** Splits the text into overlapping segments of 1,000 characters (200 characters overlap) to preserve cross-boundary semantics.
3. **Semantic Embedding:** Converts text chunks into 768-dimensional dense vectors using the `gemini-embedding-001` model.
4. **FAISS Indexing:** Builds a high-speed local vector database index mapped to a dynamic `session_id`.
5. **Contextual Retrieval:** Performs vector-distance matching when a question is asked to find the top 4 closest text chunks.
6. **Generation:** Merges context and query into a strict system-prompt and feeds it to `gemini-3.5-flash` for the final answer.

# AI Research Agent

An AI-powered research agent that will help users research topics by searching the web, analyzing information, and providing comprehensive answers.

## Current Status

This project is in its initial setup phase. Currently, only the FastAPI backend foundation is in place.

## Backend Stack

- **FastAPI** - Web framework
- **Uvicorn** - ASGI server
- **Pydantic Settings** - Environment configuration

## Setup

### 1. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

**macOS/Linux:**
```bash
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

### 4. Start the server

```bash
uvicorn app.main:app --reload
```

The server will start at `http://127.0.0.1:8000`.

### 5. Test the health endpoint

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status": "ok"}
```

Or visit the interactive docs at `http://127.0.0.1:8000/docs`.

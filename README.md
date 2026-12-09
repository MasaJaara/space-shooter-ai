# ASTRA – AI Mission Assistant

ASTRA is an intelligent AI-powered mission assistant developed for a two-player Space Shooter game using Godot Engine, Python, FastAPI, and Groq LLM.

## Project Overview

ASTRA provides interactive assistance to players by answering questions, offering gameplay tips, suggesting strategies, and encouraging teamwork between players.

This repository represents the AI component of the Space Shooter group project.

## Implemented Features

- Interactive chat interface built with Godot.
- Large Language Model integration using Groq API.
- Customized AI personality and system prompt.
- English and Arabic language support.
- Conversation memory for the last five exchanges.
- Response caching for general questions.
- Rate limiting of 10 requests per minute per IP address.
- Input validation and response validation.
- Loading indicators and request management.
- Network error and timeout handling.
- Automatic message recovery when a request fails.
- Environment-based API key management.

## Technologies Used

- Godot Engine 4
- GDScript
- Python
- FastAPI
- Groq API
- HTTPX
- Pydantic
- Uvicorn
- Git and GitHub

## System Architecture

```text
Player
  |
Godot Chat Interface
  |
HTTP Request (JSON)
  |
FastAPI Backend
  |
Validation & Rate Limiting
  |
Response Cache
  |
Groq LLM (on cache miss or bypass)
  |
AI Response
  |
Godot Chat Interface
```

## Project Structure

```text
space-shooter-ai/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
├── ai_chat.gd
├── ai_chat.gd.uid
├── ai_chat.tscn
├── project.godot
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` and provide your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Start the backend server:

```bash
python -m uvicorn main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 2. Godot Setup

1. Open Godot Engine.
2. Import the `project.godot` file.
3. Open `ai_chat.tscn`.
4. Run the scene using F6.
5. Enter a message and interact with ASTRA.

Make sure the backend server is running before sending messages.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Backend status |
| POST | /chat | Generate AI responses |
| GET | /cache/stats | View cache statistics |

## Testing

The following functionality has been successfully tested:

- AI response generation.
- Godot and FastAPI communication.
- Arabic and English responses.
- Conversation memory.
- Cache hits and misses.
- Rate limiting.
- Connection timeout handling.
- Message recovery after failed requests.

## Security and Performance

API keys are stored in environment variables and excluded from version control. The backend implements input validation, request limits, response caching, and timeout handling.

The cache and rate limiter currently use in-memory storage. Conversation memory is maintained within the active chat session.

## Current Development Status

The standalone AI assistant prototype is implemented and has passed basic functional testing.

## Future Integration

- Integration with the main Space Shooter game.
- Game-aware assistance using actual gameplay information.
- Multiplayer integration and testing.
- Visual consistency with the final game interface.
- Optional voice interaction.

## Developer

Masa Jaara

AI and LLM Integration

Space Shooter – Group 7

Academic Project – 2026

import os
import logging
import httpx
import time
import json
import hashlib
import math

from collections import OrderedDict, deque
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field


load_dotenv(Path(__file__).resolve().parent / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="ASTRA AI Backend",
    description="AI Mission Assistant for Space Shooter",
    version="1.3.0"
)


# =========================
# SYSTEM PROMPT
# =========================

SYSTEM_PROMPT = """
You are ASTRA, an intelligent AI mission assistant
inside a two-player space shooter game.

Your responsibilities:
- Help players understand the game.
- Provide useful gameplay tips.
- Suggest strategies for defeating enemies.
- Encourage teamwork between the two players.
- Help players improve their performance.

Your personality:
- Friendly, intelligent, and confident.
- Speak like a futuristic spaceship assistant.
- Address the player as Commander when appropriate.

Rules:
- Keep responses short and clear.
- Use no more than three sentences.
- Stay focused on the game and space missions.
- Respond in the same language as the player.
- Use previous conversation messages to understand context.
- Remember information within the available conversation history.
- Never claim to save information in a database.
- Never invent weapons, shields, radar, controls,
  abilities, or other unconfirmed game mechanics.
- If game details are unknown, provide general advice.
- Never claim to control the game directly.
"""


# =========================
# CACHE CONFIGURATION
# =========================

CACHE_TTL = 300
MAX_CACHE_SIZE = 100

response_cache = OrderedDict()

cache_hits = 0
cache_misses = 0

# Only general, non-personal questions are cached
CACHEABLE_QUESTIONS = {
    "who are you?",
    "what is astra?",
    "what can you do?",
    "how can players work together?",
    "give me general gameplay tips."
}


def create_cache_key(message: str):

    data = {
        "model": GROQ_MODEL,
        "system_prompt": SYSTEM_PROMPT,
        "message": message
    }

    serialized = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def remove_expired_cache():

    now = time.monotonic()

    expired_keys = [
        key
        for key, value in response_cache.items()
        if now - value["timestamp"] >= CACHE_TTL
    ]

    for key in expired_keys:
        response_cache.pop(key, None)


def get_cached_response(key: str):

    remove_expired_cache()

    if key in response_cache:

        response_cache.move_to_end(key)

        return response_cache[key]["reply"]

    return None


def save_cached_response(key: str, reply: str):

    remove_expired_cache()

    response_cache[key] = {
        "reply": reply,
        "timestamp": time.monotonic()
    }

    response_cache.move_to_end(key)

    while len(response_cache) > MAX_CACHE_SIZE:
        response_cache.popitem(last=False)


# =========================
# RATE LIMITING
# =========================

RATE_LIMIT = 10
RATE_WINDOW = 60
MAX_TRACKED_CLIENTS = 1000

request_tracker = {}


def check_rate_limit(client_ip: str):

    now = time.monotonic()

    # Remove expired requests and inactive clients
    for ip, timestamps in list(request_tracker.items()):

        while timestamps and now - timestamps[0] >= RATE_WINDOW:
            timestamps.popleft()

        if not timestamps:
            del request_tracker[ip]

    # Register a new client
    if client_ip not in request_tracker:

        if len(request_tracker) >= MAX_TRACKED_CLIENTS:

            raise HTTPException(
                status_code=503,
                detail="Server is busy. Please try again later."
            )

        request_tracker[client_ip] = deque()

    requests = request_tracker[client_ip]

    # Block requests exceeding the allowed limit
    if len(requests) >= RATE_LIMIT:

        retry_after = max(
            1,
            math.ceil(
                RATE_WINDOW - (now - requests[0])
            )
        )

        logger.warning("RATE LIMIT EXCEEDED")

        raise HTTPException(
            status_code=429,
            detail=(
                f"Too many messages. "
                f"Please wait {retry_after} seconds."
            ),
            headers={
                "Retry-After": str(retry_after)
            }
        )

    # Record the accepted request
    requests.append(now)


# =========================
# REQUEST MODELS
# =========================

class HistoryMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=4000
    )


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=500
    )

    history: list[HistoryMessage] = Field(
        default_factory=list,
        max_length=10
    )


# =========================
# API ENDPOINTS
# =========================

@app.get("/")
def home():

    return {
        "name": "ASTRA",
        "status": "online",
        "model": GROQ_MODEL,
        "message": "ASTRA AI Backend is running!"
    }


@app.get("/cache/stats")
async def cache_stats():

    remove_expired_cache()

    total = cache_hits + cache_misses

    hit_rate = (
        round(cache_hits / total * 100, 2)
        if total > 0
        else 0
    )

    return {
        "cache_size": len(response_cache),
        "max_cache_size": MAX_CACHE_SIZE,
        "ttl_seconds": CACHE_TTL,
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "hit_rate": hit_rate
    }


@app.post("/chat")
async def chat(
    request: ChatRequest,
    http_request: Request
):

    global cache_hits, cache_misses

    # =========================
    # CHECK RATE LIMIT
    # =========================

    client_ip = (
        http_request.client.host
        if http_request.client
        else "unknown"
    )

    check_rate_limit(client_ip)

    # =========================
    # VALIDATE REQUEST
    # =========================

    user_message = request.message.strip()

    if not user_message:

        raise HTTPException(
            status_code=400,
            detail="Please enter a valid message."
        )

    if not GROQ_API_KEY:

        raise HTTPException(
            status_code=503,
            detail="AI service is not configured."
        )

    # =========================
    # CHECK CACHE
    # =========================

    # Cache only general questions without personal history
    use_cache = (
        not request.history
        and user_message.lower() in CACHEABLE_QUESTIONS
    )

    cache_key = None

    if use_cache:

        cache_key = create_cache_key(user_message)

        cached_reply = get_cached_response(cache_key)

        if cached_reply is not None:

            cache_hits += 1

            logger.info("CACHE HIT")

            return {
                "reply": cached_reply,
                "cached": True
            }

        cache_misses += 1

        logger.info("CACHE MISS")

    else:

        logger.info("CACHE BYPASS")

    # =========================
    # GROQ API REQUEST
    # =========================

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # Include conversation memory
    for item in request.history:

        messages.append({
            "role": item.role,
            "content": item.content
        })

    # Include the current player message
    messages.append({
        "role": "user",
        "content": user_message
    })

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": 0.5,
        "reasoning_effort": "low",
        "max_completion_tokens": 512
    }

    try:

        async with httpx.AsyncClient(
            timeout=20.0
        ) as client:

            response = await client.post(
                GROQ_URL,
                headers=headers,
                json=payload
            )

            response.raise_for_status()

            data = response.json()

            reply = data["choices"][0]["message"]["content"]

            if not isinstance(reply, str) or not reply.strip():

                raise HTTPException(
                    status_code=502,
                    detail="ASTRA returned an empty response."
                )

            reply = reply.strip()

            # Save successful general responses
            if use_cache and cache_key is not None:

                save_cached_response(
                    cache_key,
                    reply
                )

            return {
                "reply": reply,
                "cached": False
            }

    # =========================
    # ERROR HANDLING
    # =========================

    except httpx.TimeoutException:

        raise HTTPException(
            status_code=504,
            detail="ASTRA is taking too long to respond."
        )

    except httpx.HTTPStatusError as error:

        logger.warning(
            "Groq API status: %s",
            error.response.status_code
        )

        if error.response.status_code == 429:

            raise HTTPException(
                status_code=429,
                detail="AI service is busy. Please try again later."
            )

        raise HTTPException(
            status_code=502,
            detail="Unable to connect to ASTRA AI service."
        )

    except httpx.RequestError:

        raise HTTPException(
            status_code=503,
            detail="Connection error. Please try again."
        )

    except (KeyError, IndexError, TypeError, ValueError):

        raise HTTPException(
            status_code=502,
            detail="Invalid response from AI service."
        )

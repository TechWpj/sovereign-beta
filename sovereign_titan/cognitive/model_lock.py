"""Global asyncio.Lock for serializing all LLM access.

The local Llama model is single-threaded -- only one generation at a time.
User chat, inner monologue (consciousness), and background tasks all
acquire this lock before calling model.generate().
"""
import asyncio

model_lock = asyncio.Lock()

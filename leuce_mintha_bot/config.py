from __future__ import annotations
import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()
FREE_TIER_GEMINI_MODELS=frozenset({"gemini-3.5-flash-lite","gemini-3.1-flash-lite"})
def _int(name,default,minimum):
    try: return max(minimum,int(os.getenv(name,str(default))))
    except (TypeError,ValueError): return default
def _float(name,default,minimum):
    try: return max(minimum,float(os.getenv(name,str(default))))
    except (TypeError,ValueError): return default
def _fallbacks(primary):
    raw=os.getenv("GEMINI_FALLBACK_MODELS","gemini-3.1-flash-lite")
    return tuple(dict.fromkeys(x.strip() for x in raw.split(",") if x.strip() in FREE_TIER_GEMINI_MODELS and x.strip()!=primary))
@dataclass(frozen=True,slots=True)
class Settings:
    discord_token:str
    gemini_api_key:str
    groq_api_key:str
    gemini_model:str
    gemini_fallback_models:tuple[str,...]
    groq_model:str
    gemini_thinking_level:str
    gemini_model_timeout_seconds:float
    bot_prefix:str
    max_history:int
    max_output_tokens:int
    max_input_chars:int
    user_cooldown:float
    max_concurrent_requests:int
    max_queue_wait:float
    request_timeout:float
    max_retries:int
    memory_ttl_seconds:int
    max_conversations:int
    memory_prune_interval:float
    cooldown_prune_interval:float
    max_cooldown_entries:int
    port:int
_model=os.getenv("GEMINI_MODEL","gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
_history=_int("MAX_HISTORY",16,4)
if _history%2: _history+=1
_thinking=os.getenv("GEMINI_THINKING_LEVEL","minimal").strip().casefold() or "minimal"
if _thinking not in {"minimal","low","medium","high"}: _thinking="minimal"
SETTINGS=Settings(
    discord_token=os.getenv("DISCORD_TOKEN","").strip(),
    gemini_api_key=os.getenv("GEMINI_API_KEY","").strip(),
    groq_api_key=os.getenv("GROQ_API_KEY","").strip(),
    gemini_model=_model,
    gemini_fallback_models=_fallbacks(_model),
    groq_model=os.getenv("GROQ_MODEL","llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile",
    gemini_thinking_level=_thinking,
    gemini_model_timeout_seconds=min(60.0,max(5.0,_float("GEMINI_MODEL_TIMEOUT_SECONDS",20.0,5.0))),
    bot_prefix=os.getenv("BOT_PREFIX","lm!").strip() or "lm!",
    max_history=_history,
    max_output_tokens=_int("MAX_OUTPUT_TOKENS",768,128),
    max_input_chars=_int("MAX_INPUT_CHARS",6000,500),
    user_cooldown=_float("USER_COOLDOWN",2.0,0.0),
    max_concurrent_requests=_int("MAX_CONCURRENT_REQUESTS",3,1),
    max_queue_wait=_float("MAX_QUEUE_WAIT",20.0,1.0),
    request_timeout=_float("REQUEST_TIMEOUT",45.0,5.0),
    max_retries=_int("MAX_RETRIES",2,0),
    memory_ttl_seconds=_int("MEMORY_TTL_SECONDS",21600,60),
    max_conversations=_int("MAX_CONVERSATIONS",500,10),
    memory_prune_interval=_float("MEMORY_PRUNE_INTERVAL",900.0,30.0),
    cooldown_prune_interval=_float("COOLDOWN_PRUNE_INTERVAL",3600.0,60.0),
    max_cooldown_entries=_int("MAX_COOLDOWN_ENTRIES",5000,100),
    port=_int("PORT",10000,1),
)
DISCORD_TOKEN=SETTINGS.discord_token
GEMINI_API_KEY=SETTINGS.gemini_api_key
GROQ_API_KEY=SETTINGS.groq_api_key
GEMINI_MODEL=SETTINGS.gemini_model
GEMINI_FALLBACK_MODELS=SETTINGS.gemini_fallback_models
GROQ_MODEL=SETTINGS.groq_model
GEMINI_THINKING_LEVEL=SETTINGS.gemini_thinking_level
BOT_PREFIX=SETTINGS.bot_prefix
MAX_HISTORY=SETTINGS.max_history
MAX_OUTPUT_TOKENS=SETTINGS.max_output_tokens
MAX_INPUT_CHARS=SETTINGS.max_input_chars
DISCORD_MESSAGE_LIMIT=2000
USER_COOLDOWN=SETTINGS.user_cooldown
MAX_CONCURRENT_REQUESTS=SETTINGS.max_concurrent_requests
MAX_QUEUE_WAIT=SETTINGS.max_queue_wait
REQUEST_TIMEOUT=SETTINGS.request_timeout
MEMORY_TTL_SECONDS=SETTINGS.memory_ttl_seconds
MAX_CONVERSATIONS=SETTINGS.max_conversations
MEMORY_PRUNE_INTERVAL=SETTINGS.memory_prune_interval
COOLDOWN_PRUNE_INTERVAL=SETTINGS.cooldown_prune_interval
MAX_COOLDOWN_ENTRIES=SETTINGS.max_cooldown_entries
PORT=SETTINGS.port
def _placeholder(value):
    normalized=value.strip().casefold()
    return not normalized or normalized.startswith(("your_","replace_me","placeholder_")) or normalized in {"changeme","change_me","paste_key_here"}
def validate():
    if _placeholder(DISCORD_TOKEN): raise RuntimeError("DISCORD_TOKEN is missing or still contains a placeholder.")
    if _placeholder(GEMINI_API_KEY): raise RuntimeError("GEMINI_API_KEY is missing or still contains a placeholder.")
    if GEMINI_MODEL not in FREE_TIER_GEMINI_MODELS:
        raise RuntimeError("GEMINI_MODEL must be one of the supported Lite models: "+", ".join(sorted(FREE_TIER_GEMINI_MODELS)))

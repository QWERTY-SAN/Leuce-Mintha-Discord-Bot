from __future__ import annotations
import os
import threading
import time
from pathlib import Path
from typing import Any
from flask import Flask,jsonify,send_from_directory
from .config import GEMINI_FALLBACK_MODELS,GEMINI_MODEL,GROQ_MODEL,SETTINGS
app=Flask(__name__)
STATIC_DIR=Path(__file__).resolve().parent/"static"
_started_at=time.monotonic()
_lock=threading.Lock()
_state:dict[str,Any]={"ready":False,"user":None,"guild_count":0,"last_successful_model":None,"gemini_fallback_count":0,"groq_fallback_count":0,"ai_requests":0,"ai_failures":0,"active_requests":0,"active_conversations":0,"last_error":None}
def update_discord_state(**values:Any)->None:
    with _lock:
        _state.update(values)
        if values.get("ready") is True: _state["last_error"]=None
def update_provider_state(**values:Any)->None:
    allowed={"last_successful_model","gemini_fallback_count","groq_fallback_count"}
    with _lock:
        for key,value in values.items():
            if key in allowed: _state[key]=value
def update_runtime_state(**values:Any)->None:
    allowed={"ai_requests","ai_failures","active_requests","active_conversations","last_error"}
    with _lock:
        for key,value in values.items():
            if key in allowed: _state[key]=value
def _snapshot()->dict[str,Any]:
    with _lock: state=dict(_state)
    return {"service":"leuce-mintha-discord-bot","name":"Leuce & Mintha Discord AI","game":"Aether Gazer","status":"ready" if state["ready"] else "starting","uptime_seconds":max(0,round(time.monotonic()-_started_at)),"gemini_model":GEMINI_MODEL,"gemini_fallback_models":list(GEMINI_FALLBACK_MODELS),"groq_model":GROQ_MODEL,"groq_configured":bool(SETTINGS.groq_api_key),**state}
@app.get("/")
@app.get("/dashboard")
def dashboard(): return send_from_directory(STATIC_DIR,"index.html",max_age=0)
@app.get("/api/status")
def api_status(): return jsonify({"status":"ok",**_snapshot()})
@app.get("/health")
def health(): return jsonify({"status":"ok",**_snapshot()}),200
@app.get("/ready")
def ready():
    state=_snapshot(); ready_now=bool(state["ready"])
    return jsonify({"status":"ready" if ready_now else "not-ready",**state}),200 if ready_now else 503
def _default_web_host()->str:
    return "0.0.0.0" if os.getenv("RENDER") else "127.0.0.1"
def start_web_server()->threading.Thread:
    host=os.getenv("WEB_HOST",_default_web_host())
    thread=threading.Thread(target=lambda:app.run(host=host,port=SETTINGS.port,debug=False,use_reloader=False,threaded=True),name="leuce-mintha-web",daemon=True)
    thread.start()
    return thread

from __future__ import annotations
import asyncio
from .config import MAX_CONCURRENT_REQUESTS,MAX_QUEUE_WAIT
from .gemini_client import GeminiError,GeminiService
from .memory import ConversationKey,ConversationMemory
class LeuceMinthaChat:
    def __init__(self,gemini:GeminiService,memory:ConversationMemory)->None:
        self.gemini=gemini; self.memory=memory; self._semaphore=asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        self._active_requests=0; self._total_requests=0; self._failed_requests=0
    @property
    def active_requests(self)->int: return self._active_requests
    @property
    def total_requests(self)->int: return self._total_requests
    @property
    def failed_requests(self)->int: return self._failed_requests
    @property
    def max_concurrent_requests(self)->int: return MAX_CONCURRENT_REQUESTS
    async def ask(self,key:ConversationKey,message:str,mode:str)->str:
        try: await asyncio.wait_for(self._semaphore.acquire(),timeout=MAX_QUEUE_WAIT)
        except asyncio.TimeoutError as exc: raise RuntimeError("The response queue is currently full. Please try again shortly.") from exc
        self._active_requests+=1; self._total_requests+=1
        try:
            async with self.memory.session(key) as session:
                reply=await self.gemini.generate(session.history,message,mode)
                if not reply or not reply.strip(): raise GeminiError("The AI provider returned an empty response.")
                session.commit(message,reply.strip())
                return reply.strip()
        except Exception:
            self._failed_requests+=1
            raise
        finally:
            self._active_requests=max(0,self._active_requests-1); self._semaphore.release()
    async def reset(self,key:ConversationKey)->None: await self.memory.reset(key)
    async def prune_memory(self)->int: return await self.memory.prune()
    async def close(self)->None: await self.gemini.close()

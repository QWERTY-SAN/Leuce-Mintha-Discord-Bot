from __future__ import annotations
import asyncio
from typing import Any
from google import genai
from google.genai import types
from ...config import SETTINGS
class GeminiProvider:
    """Google Gemini transport for one configured model ID at a time."""
    def __init__(self,api_key:str)->None:
        retry=types.HttpRetryOptions(attempts=max(1,min(2,SETTINGS.max_retries+1)),initial_delay=.5,max_delay=2.0,exp_base=2.0,jitter=.5,http_status_codes=[408,429,500,502,503,504])
        self.client=genai.Client(api_key=api_key,http_options=types.HttpOptions(timeout=int(SETTINGS.request_timeout*1000),retry_options=retry))
    @staticmethod
    def status_code(exc:Exception)->int|None:
        value=getattr(exc,"status_code",None)
        if value is None: value=getattr(exc,"code",None)
        try: return int(value)
        except (TypeError,ValueError): return None
    async def generate(self,*,model:str,contents:list[Any],config:Any)->Any:
        timeout=min(SETTINGS.request_timeout,SETTINGS.gemini_model_timeout_seconds)
        return await asyncio.wait_for(self.client.aio.models.generate_content(model=model,contents=contents,config=config),timeout=timeout)
    async def close(self)->None:
        await self.client.aio.aclose()

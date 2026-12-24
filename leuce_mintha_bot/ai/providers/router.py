from __future__ import annotations
import logging
from typing import Any
from ...config import SETTINGS
from ...web import update_provider_state
from .gemini import GeminiProvider
from .groq import GroqProvider
logger=logging.getLogger("leuce_mintha.ai.router")
class ProviderChainError(RuntimeError):
    """All configured AI providers failed; message is safe to show to users."""
    def __init__(self,user_message:str,cause:Exception|None=None)->None:
        super().__init__(user_message)
        self.user_message=user_message
        self.cause=cause
class AIProviderRouter:
    """Gemini primary, Gemini fallback model(s), and optional Groq final fallback."""
    def __init__(self,*,gemini_provider:Any|None=None,groq_provider:Any|None=None,gemini_models:tuple[str,...]|None=None,groq_model:str|None=None)->None:
        self.gemini_provider=gemini_provider if gemini_provider is not None else (GeminiProvider(SETTINGS.gemini_api_key) if SETTINGS.gemini_api_key else None)
        self.groq_provider=groq_provider if groq_provider is not None else (GroqProvider(SETTINGS.groq_api_key) if SETTINGS.groq_api_key else None)
        self.gemini_models=tuple(dict.fromkeys(gemini_models or (SETTINGS.gemini_model,*SETTINGS.gemini_fallback_models)))
        self.groq_model=groq_model or SETTINGS.groq_model
        self.last_successful_model=None
        self.gemini_fallback_count=0
        self.groq_fallback_count=0
    @staticmethod
    def _status_code(exc:Exception)->int|None:
        return GeminiProvider.status_code(exc)
    def _publish_state(self)->None:
        update_provider_state(last_successful_model=self.last_successful_model,gemini_fallback_count=self.gemini_fallback_count,groq_fallback_count=self.groq_fallback_count)
    async def generate(self,*,contents:list[Any],config:Any,max_tokens:int)->str:
        failures=[]
        statuses=[]
        primary=SETTINGS.gemini_model
        if self.gemini_provider:
            for index,model in enumerate(self.gemini_models):
                try:
                    response=await self.gemini_provider.generate(model=model,contents=contents,config=config)
                    result=getattr(response,"text",None)
                    if not isinstance(result,str) or not result.strip(): raise RuntimeError(f"Gemini model {model} returned an empty response.")
                except Exception as exc:
                    status=self._status_code(exc)
                    failures.append(exc); statuses.append(status)
                    if status in {401,403}:
                        logger.error("Gemini credentials rejected (%s); skipping remaining Gemini models.",status)
                        break
                    if index+1<len(self.gemini_models):
                        logger.warning("Gemini model %s failed (%s); trying %s.",model,status or type(exc).__name__,self.gemini_models[index+1])
                    else: logger.warning("Gemini model %s failed; trying Groq if configured.",model)
                else:
                    if model!=primary:
                        self.gemini_fallback_count+=1
                        logger.warning("Gemini fallback succeeded: primary=%s selected=%s",primary,model)
                    self.last_successful_model=model
                    self._publish_state()
                    return result.strip()
        groq_error=None
        if self.groq_provider:
            try:
                result=await self.groq_provider.generate(model=self.groq_model,contents=contents,system_instruction=getattr(config,"system_instruction",None),max_tokens=max_tokens,timeout_seconds=min(SETTINGS.request_timeout,SETTINGS.gemini_model_timeout_seconds))
                self.groq_fallback_count+=1
                self.last_successful_model=f"groq:{self.groq_model}"
                self._publish_state()
                logger.warning("Groq fallback succeeded after Gemini failure: model=%s",self.groq_model)
                return result
            except Exception as exc:
                groq_error=exc
                logger.warning("Groq fallback failed: %s",type(exc).__name__)
        elif not self.gemini_provider: failures.append(RuntimeError("No AI provider is configured."))
        errors=[*failures,*([groq_error] if groq_error else [])]
        cause=errors[-1] if errors else None
        if 429 in statuses: message="The AI providers are rate-limiting requests. Please try again shortly."
        elif statuses and all(status==404 for status in statuses): message="The configured Gemini models were not found. Check model names and API availability."
        elif not self.groq_provider: message="Gemini is unavailable and Groq fallback is not configured. Set GROQ_API_KEY to enable the final fallback."
        else: message="All configured AI providers are temporarily unavailable. Please try again shortly."
        raise ProviderChainError(message,cause) from cause
    async def close(self)->None:
        for name,provider in (("Gemini",self.gemini_provider),("Groq",self.groq_provider)):
            if provider is None: continue
            try: await provider.close()
            except Exception as exc: logger.warning("%s client close failed: %s",name,type(exc).__name__)

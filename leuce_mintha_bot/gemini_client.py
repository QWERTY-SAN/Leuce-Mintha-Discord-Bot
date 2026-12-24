from __future__ import annotations
from collections.abc import Sequence
from google.genai import types
from .ai.providers.router import AIProviderRouter,ProviderChainError
from .config import MAX_INPUT_CHARS,MAX_OUTPUT_TOKENS,SETTINGS
from .knowledge.lore import build_lore_context
from .memory import MessageTurn
from .persona import build_persona
GeminiError=ProviderChainError
class GeminiService:
    """Build duo-aware prompts and delegate model selection to the provider router."""
    def __init__(self,api_key:str|None=None,model:str|None=None,max_output_tokens:int=MAX_OUTPUT_TOKENS,thinking_level:str=SETTINGS.gemini_thinking_level,*,router:AIProviderRouter|None=None)->None:
        self.model=model or SETTINGS.gemini_model; self.max_output_tokens=max_output_tokens; self.thinking_level=thinking_level
        self.router=router or AIProviderRouter()
    @property
    def last_successful_model(self)->str|None: return self.router.last_successful_model
    @property
    def gemini_fallback_count(self)->int: return self.router.gemini_fallback_count
    @property
    def groq_fallback_count(self)->int: return self.router.groq_fallback_count
    @staticmethod
    def _trim_message(text:str)->str:
        text=text.strip()
        if len(text)<=MAX_INPUT_CHARS: return text
        return text[:MAX_INPUT_CHARS-80].rstrip()+"\n\n[Message truncated.]"
    @classmethod
    def build_contents(cls,history:Sequence[MessageTurn],user_message:str)->list[types.Content]:
        contents=[]
        for turn in history:
            if turn.role in {"user","model"} and turn.text.strip():
                contents.append(types.Content(role=turn.role,parts=[types.Part.from_text(text=turn.text)]))
        contents.append(types.Content(role="user",parts=[types.Part.from_text(text=cls._trim_message(user_message))]))
        return contents
    async def generate(self,history:Sequence[MessageTurn],user_message:str,mode:str)->str:
        config=types.GenerateContentConfig(system_instruction=build_persona(mode,build_lore_context(user_message)),max_output_tokens=self.max_output_tokens,thinking_config=types.ThinkingConfig(thinking_level=self.thinking_level))
        return await self.router.generate(contents=self.build_contents(history,user_message),config=config,max_tokens=self.max_output_tokens)
    async def close(self)->None: await self.router.close()

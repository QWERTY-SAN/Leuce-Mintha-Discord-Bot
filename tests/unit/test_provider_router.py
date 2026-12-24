import asyncio
from types import SimpleNamespace
import pytest
from leuce_mintha_bot.ai.providers.router import AIProviderRouter,ProviderChainError

class FakeGemini:
    def __init__(self,outcomes): self.outcomes=list(outcomes); self.calls=[]
    async def generate(self,**kwargs):
        self.calls.append(kwargs["model"]); outcome=self.outcomes.pop(0)
        if isinstance(outcome,Exception): raise outcome
        return SimpleNamespace(text=outcome)
    async def close(self): pass
class FakeGroq:
    def __init__(self,outcome="groq answer"): self.outcome=outcome; self.calls=0
    async def generate(self,**kwargs):
        self.calls+=1
        if isinstance(self.outcome,Exception): raise self.outcome
        return self.outcome
    async def close(self): pass

def test_primary_gemini_success_does_not_call_fallbacks():
    async def scenario():
        gemini=FakeGemini(["primary answer"]); groq=FakeGroq()
        router=AIProviderRouter(gemini_provider=gemini,groq_provider=groq,gemini_models=("gemini-primary","gemini-fallback"))
        result=await router.generate(contents=[],config=SimpleNamespace(system_instruction="persona"),max_tokens=100)
        assert result=="primary answer" and gemini.calls==["gemini-primary"] and groq.calls==0
        assert router.last_successful_model=="gemini-primary"
    asyncio.run(scenario())

def test_gemini_fallback_then_groq_order_is_preserved():
    async def scenario():
        gemini=FakeGemini([RuntimeError("primary down"),"fallback answer"]); groq=FakeGroq()
        router=AIProviderRouter(gemini_provider=gemini,groq_provider=groq,gemini_models=("gemini-3.5","gemini-3.1"))
        result=await router.generate(contents=[],config=SimpleNamespace(system_instruction="persona"),max_tokens=100)
        assert result=="fallback answer" and gemini.calls==["gemini-3.5","gemini-3.1"] and groq.calls==0
        assert router.gemini_fallback_count==1
    asyncio.run(scenario())

def test_groq_is_used_after_all_gemini_models_fail():
    async def scenario():
        gemini=FakeGemini([RuntimeError("primary down"),RuntimeError("fallback down")]); groq=FakeGroq("groq answer")
        router=AIProviderRouter(gemini_provider=gemini,groq_provider=groq,gemini_models=("gemini-3.5","gemini-3.1"))
        result=await router.generate(contents=[],config=SimpleNamespace(system_instruction="persona"),max_tokens=100)
        assert result=="groq answer" and groq.calls==1
        assert router.last_successful_model.startswith("groq:") and router.groq_fallback_count==1
    asyncio.run(scenario())

def test_all_provider_failures_raise_safe_error():
    async def scenario():
        gemini=FakeGemini([RuntimeError("primary down")]); groq=FakeGroq(RuntimeError("groq down"))
        router=AIProviderRouter(gemini_provider=gemini,groq_provider=groq,gemini_models=("gemini-primary",))
        with pytest.raises(ProviderChainError):
            await router.generate(contents=[],config=SimpleNamespace(system_instruction="persona"),max_tokens=100)
    asyncio.run(scenario())

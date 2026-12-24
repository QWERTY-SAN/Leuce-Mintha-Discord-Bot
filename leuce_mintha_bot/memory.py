from __future__ import annotations
import asyncio
import time
from collections import OrderedDict,deque
from contextlib import asynccontextmanager
from dataclasses import dataclass,field
from typing import AsyncIterator,TypeAlias
ConversationKey:TypeAlias=tuple[int,int]
@dataclass(slots=True)
class MessageTurn:
    role:str
    text:str
@dataclass(slots=True)
class Conversation:
    turns:deque[MessageTurn]
    touched_at:float=field(default_factory=time.monotonic)
    lock:asyncio.Lock=field(default_factory=asyncio.Lock)
class ConversationMemory:
    """Bounded, TTL-based memory with per-conversation async sessions."""
    def __init__(self,max_messages:int,ttl_seconds:int,max_conversations:int)->None:
        count=max(4,max_messages); self.max_messages=count if count%2==0 else count+1
        self.ttl_seconds=max(60,ttl_seconds); self.max_conversations=max(10,max_conversations)
        self._data:OrderedDict[ConversationKey,Conversation]=OrderedDict()
        self._index_lock=asyncio.Lock()
    def _expired(self,conversation:Conversation,now:float)->bool:
        return now-conversation.touched_at>=self.ttl_seconds
    def _prune_locked(self,now:float,exclude_key:ConversationKey|None=None)->int:
        removed=0
        for key in list(self._data):
            item=self._data[key]
            if key!=exclude_key and self._expired(item,now) and not item.lock.locked():
                self._data.pop(key,None); removed+=1
        while len(self._data)>self.max_conversations:
            candidate=next((key for key,item in self._data.items() if key!=exclude_key and not item.lock.locked()),None)
            if candidate is None: break
            self._data.pop(candidate,None); removed+=1
        return removed
    async def _get_or_create(self,key:ConversationKey)->Conversation:
        async with self._index_lock:
            now=time.monotonic(); self._prune_locked(now,exclude_key=key)
            item=self._data.get(key)
            if item is not None and self._expired(item,now) and not item.lock.locked():
                self._data.pop(key,None); item=None
            if item is None:
                item=Conversation(turns=deque(maxlen=self.max_messages)); self._data[key]=item
            else:
                item.touched_at=now; self._data.move_to_end(key)
            return item
    @asynccontextmanager
    async def session(self,key:ConversationKey)->AsyncIterator["MemorySession"]:
        item=await self._get_or_create(key)
        async with item.lock:
            now=time.monotonic()
            if self._expired(item,now): item.turns.clear()
            item.touched_at=now
            yield MemorySession(item)
    async def snapshot(self,key:ConversationKey,limit:int|None=None)->list[MessageTurn]:
        async with self._index_lock:
            item=self._data.get(key)
            if item is None or self._expired(item,time.monotonic()): return []
        async with item.lock:
            history=list(item.turns)
            return history[-limit:] if limit is not None else history
    async def reset(self,key:ConversationKey)->None:
        async with self._index_lock: self._data.pop(key,None)
    async def clear(self,key:ConversationKey)->None: await self.reset(key)
    async def clear_all(self)->None:
        async with self._index_lock: self._data.clear()
    async def prune(self)->int:
        async with self._index_lock: return self._prune_locked(time.monotonic())
    async def conversation_count(self)->int:
        async with self._index_lock:
            self._prune_locked(time.monotonic()); return len(self._data)
    async def message_count(self,key:ConversationKey)->int:
        async with self._index_lock:
            item=self._data.get(key)
            if item is None or self._expired(item,time.monotonic()): return 0
        async with item.lock: return len(item.turns)
class MemorySession:
    def __init__(self,conversation:Conversation)->None: self._conversation=conversation
    @property
    def history(self)->list[MessageTurn]: return list(self._conversation.turns)
    def commit(self,user_text:str,assistant_text:str)->None:
        self._conversation.turns.append(MessageTurn("user",user_text))
        self._conversation.turns.append(MessageTurn("model",assistant_text))
        self._conversation.touched_at=time.monotonic()

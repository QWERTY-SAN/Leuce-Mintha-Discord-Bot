import asyncio
from leuce_mintha_bot.memory import ConversationMemory

def test_memory_isolated_by_user_and_channel():
    async def scenario():
        memory=ConversationMemory(max_messages=4,ttl_seconds=60,max_conversations=10)
        first=(11,100); second=(12,100)
        async with memory.session(first) as session: session.commit("hello","hello back")
        assert await memory.message_count(first)==2
        assert await memory.message_count(second)==0
        assert await memory.conversation_count()==1
    asyncio.run(scenario())

def test_failed_or_uncommitted_turn_is_not_saved():
    async def scenario():
        memory=ConversationMemory(max_messages=4,ttl_seconds=60,max_conversations=10)
        async with memory.session((1,2)): pass
        assert await memory.message_count((1,2))==0
    asyncio.run(scenario())

def test_history_is_bounded_to_complete_turn_pairs():
    async def scenario():
        memory=ConversationMemory(max_messages=4,ttl_seconds=60,max_conversations=10)
        async with memory.session((1,2)) as session:
            for index in range(4): session.commit(f"u{index}",f"a{index}")
        history=await memory.snapshot((1,2))
        assert len(history)==4
        assert [turn.text for turn in history]==["u2","a2","u3","a3"]
    asyncio.run(scenario())

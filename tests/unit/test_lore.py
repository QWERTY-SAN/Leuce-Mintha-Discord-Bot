from leuce_mintha_bot.knowledge.lore import build_lore_context

def test_lore_context_returns_source_tracked_facts_for_duo_questions():
    context=build_lore_context("What does Mintha use in combat?")
    assert "armored fists" in context
    assert "Reference pages:" in context
    assert "not a live game database" in context

def test_lore_context_does_not_add_unrelated_fact_dump():
    assert build_lore_context("Can you help me write a short message?")==""

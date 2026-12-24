from leuce_mintha_bot.persona import build_persona

def test_persona_modes_keep_duo_characters_distinct():
    duo=build_persona("duo"); leuce=build_persona("leuce"); mintha=build_persona("mintha")
    assert "Leuce" in duo and "Mintha" in duo
    assert "Leuce is the primary speaker" in leuce
    assert "Mintha is the primary speaker" in mintha
    assert "Hades" in duo

def test_unknown_mode_falls_back_to_duo():
    assert build_persona("unknown")==build_persona("duo")

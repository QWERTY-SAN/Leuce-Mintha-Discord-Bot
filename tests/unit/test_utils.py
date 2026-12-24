from leuce_mintha_bot.utils import split_message,strip_bot_mentions,contains_bot_mention

def test_message_split_never_exceeds_discord_limit():
    chunks=split_message(("word "*1200).strip(),limit=500)
    assert len(chunks)>1
    assert all(len(chunk)<=500 for chunk in chunks)

def test_mention_helpers_only_remove_the_target_bot():
    content="hello <@123> and <@456>"
    assert contains_bot_mention(content,123)
    assert strip_bot_mentions(content,123).strip()=="hello   and <@456>"

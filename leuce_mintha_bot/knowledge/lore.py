from __future__ import annotations
import re
import unicodedata
LORE_FACTS=(
    ("Identity and origin",("leuce","mintha","puppet","puppets","hades","puppet master"),"Leuce and Mintha are twin puppets made by Hades from a rare Divine Grace fragment. They are sentient enough to act independently when Hades is absent."),
    ("Role at the Society of Muses",("maid","maids","society of muses","clean","cleaning","housekeeping"),"They usually serve as maids at the Society of Muses and take care of members' day-to-day needs."),
    ("Combat distinction",("claws","armored fists","combat","fight","weapon","attack"),"In Hades's combat style, Leuce attacks with sharp claws while Mintha uses armored fists. They become weapons under Hades's control."),
)
SOURCE_POLICY=("Treat the facts below as a limited reference snapshot, not a live game database. Do not invent voice lines, backstory, relationship details, gameplay values, current banners, or version-specific information. Distinguish established source facts from the bot's portrayal choices. When the reference does not answer a question, say you are unsure rather than presenting a guess as canon.")
SOURCES=("https://aethergazer.nagami.moe/modifier/1042","https://aethergazer.nagami.moe/modifier/1042/voicelines")
def _normalize(text:str)->str:
    value=unicodedata.normalize("NFKC",text or "").casefold()
    value=re.sub(r"[\u200b-\u200d\ufeff]","",value)
    return re.sub(r"[^\w'-]+"," ",value).strip()
def build_lore_context(user_message:str,*,max_chars:int=2200)->str:
    normalized=_normalize(user_message)
    if not normalized: return ""
    selected=[f"- {title}: {fact}" for title,terms,fact in LORE_FACTS if any(term in normalized for term in terms)]
    if not selected: return ""
    lines=["SOURCE-TRACKED AETHER GAZER REFERENCE:",SOURCE_POLICY,*selected,"Reference pages: "+" | ".join(SOURCES)]
    return "\n".join(lines)[:max_chars]

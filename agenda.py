"""Extract reviewable agenda leads, never commitments, from local transcript rows."""
import re
import unicodedata

CUES = {
    "pt": {
        "topic": r"(?:(?:primeiro|segundo|terceiro|proximo) (?:ponto|assunto)|(?:vamos falar|precisamos conversar) sobre)\b",
        "action": r"(?:proxim[oa]s? (?:passos?|acoes)|ficou (?:combinado|decidido)|(?:eu |nos )?vamos (?:enviar|revisar|marcar|preparar|abrir|entregar|verificar|atualizar)|eu (?:vou|fico de)|precisamos)\b",
    },
    "en": {
        "topic": r"(?:(?:first|second|third|next) (?:item|topic)|(?:let's|we should) (?:talk about|discuss))\b",
        "action": r"(?:next steps?|action items?|we (?:agreed|decided) to|i (?:will|'ll)|we(?: will|'ll)|we need to)\b",
    },
    "es": {
        "topic": r"(?:(?:primer|segundo|tercer|proximo) (?:punto|tema)|(?:vamos a hablar|hablemos) (?:de|sobre))\b",
        "action": r"(?:proximos? pasos?|tareas pendientes|acordamos|quedamos en|se decidio|(?:yo )?me encargo|(?:yo )?voy a|tenemos que)\b",
    },
}
CONTRARY = {
    "pt": re.compile(r"\b(?:nao|nunca|talvez)\b"),
    "en": re.compile(r"\b(?:no|not|never|won't|don't|doesn't|didn't|shouldn't|can't|cannot|maybe)\b"),
    "es": re.compile(r"\b(?:no|nunca|jamas|quizas|quiza)\b"),
}


def draft_agenda(phrases, language):
    patterns = CUES.get(language, {})
    out, seen = [], set()
    if not patterns:
        return out
    for phrase in phrases:
        original = phrase["text"].strip()
        if not original or "?" in original or "¿" in original:
            continue
        normalized = "".join(c for c in unicodedata.normalize("NFKD", original.casefold()) if not unicodedata.combining(c))
        normalized = re.sub(r"\s+", " ", normalized).strip(" -:\"“”").replace("’", "'")
        if normalized in seen or CONTRARY[language].search(normalized):
            continue
        for kind, pattern in patterns.items():
            match = re.match(pattern, normalized)
            if match and len(re.findall(r"\w+", normalized[match.end():])) >= 2:
                seen.add(normalized)
                out.append({"kind": kind, "seq": phrase["seq"], "text": original})
                break
    return out

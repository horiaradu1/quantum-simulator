"""QuikQuak's short answers to common campus icebreakers in English and Romanian."""

import re
import unicodedata

_ENGLISH = (
    (r"university", "Politehnica București gets my vote!"),
    (r"department|departament|faculty", "ACS, Automatică și Calculatoare, gets my vote!"),
    (r"master(?:'?s)?(?: (?:field|program|degree))?|subject|master or subject",
     "I'd study quantum computing. You get to turn linear algebra into circuits you can actually run."),
    (r"(?:quantum (?:circuit )?)?simulator", "QuikQuak, of course. I may be a little biased!"),
)
_ROMANIAN = (
    (r"universitate(?:a)?", "Eu aleg Politehnica București!"),
    (r"facultate(?:a)?|departament(?:ul)?", "Votul meu merge la ACS, Facultatea de Automatică și Calculatoare!"),
    (r"master(?:at)?(?:ul)?|materi[ea]|disciplina", "Eu aș alege calculul cuantic. Aici poți transforma algebra liniară în circuite."),
    (r"simulator(?:ul)?(?: cuantic)?", "QuikQuak, bineînțeles!"),
)


def campus_answer(question: str) -> str | None:
    """Match standalone preference questions, leaving comparisons and technical questions to the model."""
    normalized = unicodedata.normalize("NFKD", question.casefold().replace("’", "'"))
    words = "".join(char for char in normalized if not unicodedata.combining(char))
    words = " ".join(words.split()).strip(" ?!.")
    if re.fullmatch(
        r"(?:what (?:marks?|grade) should (?:we get for|i give(?: for)?)|or should i give for) "
        r"(?:(?:this|the|our) simulator|quikquak)"
        r"|(?:or )?what (?:marks?|grade) do the students deserve(?: for this simulator)?", words
    ):
        return "Maximum marks!"
    if re.fullmatch(r"ce nota (?:meritam pentru acest simulator|merita (?:simulatorul|studentii)|sa dau acestui simulator)", words):
        return "Nota maximă!"
    for topic, answer in _ENGLISH:
        pattern = (
            rf"(?:and )?(?:(?:what|which)(?: is|'s) )?(?:(?:the|your) )?"
            rf"(?:best|favou?rite) (?:{topic})(?: to study)?"
        )
        if re.fullmatch(pattern, words):
            return answer
    for topic, answer in _ROMANIAN:
        pattern = (
            rf"(?:si )?(?:care (?:este|e) )?(?:(?:cea mai buna|cel mai bun) (?:{topic})"
            rf"|(?:{topic}) (?:tau preferat|ta preferata|preferata?))"
        )
        if re.fullmatch(pattern, words):
            return answer
    return None

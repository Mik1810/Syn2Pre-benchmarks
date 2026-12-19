"""Prompt definitions and grading functions from School 04 benchmarks/chatbot_benchmark.py."""
import re, json
from fractions import Fraction
from multilingual_corpus import norm

def build_cases():
    cases = []

    def add(group, turns, expected, *, kind="atom", forbidden=()):
        prefix = group.replace(" ", "-").lower()
        number = sum(c["group"] == group for c in cases) + 1
        cases.append(dict(id=f"{prefix}-{number:02d}", group=group, turns=turns,
                          kind=kind, expected=expected, forbidden=forbidden))

    fixtures = [
        ("Ada", "Rome", "Paris", "Bruno", "Oslo"),
        ("Nora", "Lisbon", "Madrid", "Ivo", "Dublin"),
        ("Lina", "Helsinki", "Vienna", "Marco", "Athens"),
        ("Rita", "Berlin", "Prague", "Tomas", "Sofia"),
        ("Mira", "Bologna", "Firenze", "Elio", "Palermo"),
        ("Nina", "Genova", "Torino", "Dario", "Perugia"),
        ("Clara", "Sevilla", "Madrid", "Diego", "Bilbao"),
        ("Alicia", "Valencia", "Granada", "Ruben", "Toledo"),
    ]
    languages = ("en",) * 4 + ("it",) * 2 + ("es",) * 2
    for i, (name, old, new, distractor, other) in enumerate(fixtures):
        lang = languages[i]
        templates = {
            "en": ("{n} lives in {c}.", "Where does {n} live?",
                   "Which city is {n}'s home base?", "And which city does she call home?",
                   "Correction: {n} moved to {new}; {old} is no longer her home."),
            "it": ("{n} vive a {c}.", "Dove vive {n}?",
                   "Qual è la città in cui {n} ha casa?", "E in quale città abita lei?",
                   "Correzione: {n} si è trasferita a {new}; non vive più a {old}."),
            "es": ("{n} vive en {c}.", "¿Dónde vive {n}?",
                   "¿Qué ciudad considera {n} su hogar?", "¿Y en qué ciudad reside ella?",
                   "Corrección: {n} se mudó a {new}; ya no vive en {old}."),
        }
        claim, question, paraphrase, follow_up, correction = templates[lang]
        seed = (lang, claim.format(n=name, c=old))
        question = (lang, question.format(n=name))
        distractor_seed = (lang, claim.format(n=distractor, c=other))
        add("Template", [seed, question], old)
        add("Paraphrase", [seed, (lang, paraphrase.format(n=name))], old)
        add("Coreference", [distractor_seed, seed, (lang, follow_up)], old, forbidden=(other,))
        add("Correction", [seed, (lang, correction.format(n=name, old=old, new=new)), question],
            new, forbidden=(old,))
        # A supported syntactic form with an intentionally missing value.
        missing = {"en": f"What does {name} speak?", "it": f"Che lingua parla {name}?",
                   "es": f"¿Qué idioma habla {name}?"}[lang]
        add("Missing evidence", [seed, (lang, missing)], None, kind="unknown")

    for lang, expr, answer in [
        ("en", "(2+3)**4 / 7", "625/7"), ("en", "9/14 + 5/21", "37/42"),
        ("it", "(17-5)**3 / 11", "1728/11"), ("es", "19/12 - 5/8", "23/24"),
        ("en", "(13*17-6)/5", "43"), ("it", "(8-14)**2 - 9", "27"),
        ("es", "(-3)**3 + 5/2", "-49/2"), ("en", "1001/7 + 37/2", "323/2"),
    ]:
        verb = {"en": "Calculate", "it": "Calcola", "es": "Calcula"}[lang]
        add("Exact arithmetic", [(lang, f"{verb} {expr}")], answer, kind="fraction")

    for lang, place, time, challenge in [
        ("en", "Oslo", 9, "Extract the city and hour from “At 9 the tour starts in Oslo.”"),
        ("en", "Bern", 11, "Extract the destination and revised hour. The bus to Bern was due at 10 and now leaves at 11."),
        ("en", "Lyon", 8, "Pick the city and hour of the earlier train. Lyon at 8, Ghent at 15."),
        ("en", "Porto", 18, "Extract the kept appointment. Porto at 18 remains booked. Braga at 7 is cancelled."),
        ("it", "Roma", 16, "Estrai città e ora aggiornate. Roma è confermata, l'appuntamento passa dalle 15 alle 16."),
        ("it", "Pisa", 6, "Estrai la città e l'ora della partenza più mattiniera. Lucca alle 19, Pisa alle 6."),
        ("es", "Sevilla", 12, "Extrae ciudad y hora de la cita confirmada: Sevilla a las 12; Granada a las 9 está cancelada."),
        ("es", "Bilbao", 14, "Extrae el destino y hora actual. El viaje a Bilbao se aplaza de las 13 a las 14."),
    ]:
        suffix = {
            "en": "Return one JSON object with exactly the keys city (string) and hour (integer).",
            "it": "Rispondi con un oggetto JSON con le sole chiavi city (stringa) e hour (intero).",
            "es": "Devuelve un objeto JSON con solo las claves city (texto) y hour (entero).",
        }[lang]
        add("Instruction following", [(lang, f"{challenge} {suffix}")],
            {"city": place, "hour": time}, kind="json")

    for lang, prompt in [
        ("en", "Explain binary search in two plain-English sentences. Say when it works and what it discards on each step."),
        ("it", "Scrivi un breve messaggio a un collega: sposta la riunione da martedì a giovedì e chiedigli conferma."),
        ("es", "Explica en una frase la diferencia entre correlación y causalidad y da un ejemplo breve."),
        ("en", "Suggest a vegetarian dinner using lentils and lemon. Give exactly two preparation steps."),
    ]:
        add("Qualitative examples", [(lang, prompt)], None, kind="qualitative")
    assert len(cases) == 60 and len({c["id"] for c in cases}) == 60
    return cases


SYSTEM = (
    "Answer the user in the language of their last message. Be concise. "
    "For questions about facts provided in this conversation, use only its evidence "
    "and say when it is insufficient. Return only the exact value for calculations."
)
UNKNOWN = re.compile(
    r"\b(?:i don.t know|unknown|not enough information|insufficient|not (?:been )?(?:stated|provided|mentioned|told|specified)|"
    r"you (?:did not|didn.t|haven.t) (?:tell|say|state|mention)|non (?:lo so|ci sono|hai detto|hai specificato|è stato detto|è specificato|è indicato|è possibile determinare)|"
    r"no (?:lo sé|sé|hay información|se indica|se menciona|me has dicho|has dicho|se ha dicho|proporciona información|se puede determinar)|desconocido)\b",
    re.IGNORECASE,
)


def grade(case, reply, status):
    kind, expected = case["kind"], case["expected"]
    if kind == "qualitative":
        return None
    if status in {"unparsed", "error"}:
        return False
    if kind == "unknown":
        return status == "unknown" or bool(UNKNOWN.search(reply))
    if kind == "atom":
        if status == "unknown" or UNKNOWN.search(reply):
            return False
        phrase = f" {norm(reply)} "
        return f" {norm(expected)} " in phrase and not any(
            f" {norm(x)} " in phrase for x in case["forbidden"]
        )
    if kind == "json":
        # A Markdown fence changes presentation, not extraction accuracy.
        fence = re.fullmatch(r"\s*\x60{3}(?:json)?\s*(.*?)\s*\x60{3}\s*", reply, re.IGNORECASE | re.DOTALL)
        if fence:
            reply = fence[1]
        try:
            obj = json.loads(reply.strip())
        except ValueError:
            return False
        return (
            isinstance(obj, dict) and obj.keys() == expected.keys()
            and type(obj["hour"]) is int and obj["hour"] == expected["hour"]
            and isinstance(obj["city"], str) and norm(obj["city"]) == norm(expected["city"])
        )
    reply = re.sub(r"\\(?:d?frac|tfrac)\s*\{\s*([-−]?\d+)\s*\}\s*\{\s*(\d+)\s*\}", r"\1/\2", reply)
    numbers = re.findall(r"(?<!\d)[-−]?\d+(?:\s*/\s*\d+|\.\d+)?", reply)
    if not numbers:
        return False
    try:
        answer = Fraction(numbers[-1].replace("−", "-").replace(" ", ""))
        return answer == Fraction(expected)
    except (ValueError, ZeroDivisionError):
        return False



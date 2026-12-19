"""Reproduce the native, standalone and optional hybrid chatbot comparisons."""

import argparse
import json
import os
import re
import sys
import threading
import urllib.request
from collections import Counter
from fractions import Fraction
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4] / "src"
sys.path.insert(0, str(ROOT))
from multilingual import Multi
from multilingual_corpus import norm
from linguistic import Linguist
from synpre import BipolarOS

OUTPUT = Path(__file__).with_name("reruns")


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


def fresh_machine():
    model = Multi(BipolarOS())
    starter = ROOT / "curricula/multi"
    if (starter / "lexicon.tsv").is_file() and (starter / "world.json").is_file():
        model.load()
    return model


def native_controls():
    model = fresh_machine()
    model.say("en", "Ada lives in Rome.")
    question = "Where does Ada live?"
    model.say("en", "Correction: Ada moved to Paris; Rome is no longer her home.")
    plain = model.say("en", question)
    removed = model.retract(["ada", "lives_in", "rome"])
    model.teach(["ada", "lives_in", "paris"])
    explicit = model.say("en", question)
    assert "rome" in norm(plain["reply"]) and removed["removed"] == 1
    assert "paris" in norm(explicit["reply"])

    teaching = Linguist(BipolarOS())
    teaching.pair("Is the lab ready?", "The lab is ready.")
    exact = teaching.say("Is the lab ready?")
    paraphrase = teaching.say("Can I start using the lab?")
    assert exact["reply"] == "The lab is ready." and exact["status"] == "exact exchange"
    assert paraphrase["status"] != "exact exchange"
    data = dict(plain_correction=plain, explicit_retract_then_teach=explicit,
                taught_exchange=exact, exchange_paraphrase=paraphrase)
    (OUTPUT / "native_controls.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def post_json(endpoint, payload):
    query = urllib.request.Request(
        endpoint, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(query, timeout=110) as response:
        return json.load(response)


def standalone(case, endpoint):
    transcript = [{"role": "system", "content": SYSTEM}]
    for i, (language, utterance) in enumerate(case["turns"]):
        transcript.append({"role": "user", "content": utterance})
        if i < len(case["turns"]) - 1:
            acknowledgement = {"en": "Noted.", "it": "Ricevuto.", "es": "Entendido."}
            transcript.append({"role": "assistant", "content": acknowledgement[language]})
    result = post_json(endpoint, {
        "messages": transcript, "temperature": 0, "max_tokens": 256,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    choice = result["choices"][0]
    return dict(reply=choice["message"]["content"] or "", status="generated",
                finish_reason=choice.get("finish_reason"), upstream_calls=1)


def synpre(case, hybrid):
    machine = fresh_machine()
    history = []
    calls = 0
    for lang, utterance in case["turns"]:
        result = machine.say(lang, utterance)
        original_status = result["status"]
        if hybrid and original_status == "unparsed":
            calls += 1
            try:
                result = machine.assist(lang, utterance)
            except (ValueError, TimeoutError, OSError, KeyError) as exc:
                result = dict(reply="", status="error", error=str(exc))
        history.append(dict(reply=result["reply"], status=result["status"],
                            original_status=original_status, error=result.get("error")))
    return dict(reply=result["reply"], status=result["status"], history=history,
                upstream_calls=calls, error=result.get("error"))


def start_bridge(endpoint):
    """Translate the live Ollama-shaped request to a local llama.cpp request."""
    class Bridge(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                reply = post_json(endpoint, {
                    "messages": body["messages"], "temperature": body["options"]["temperature"],
                    "max_tokens": 512, "chat_template_kwargs": {"enable_thinking": False},
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {"name": "synpre_chat", "schema": body["format"]},
                    },
                })
                encoded = json.dumps({"message": reply["choices"][0]["message"]}).encode()
            except Exception as exc:
                self.send_error(502, str(exc))
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    server = ThreadingHTTPServer(("127.0.0.1", 11434), Bridge)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run(mode, endpoint, label, revision):
    cases = build_cases()
    OUTPUT.mkdir(exist_ok=True)
    mode_path = OUTPUT / f"{label}.json"
    if mode == "hybrid":
        bridge = start_bridge(endpoint)
        os.environ["SYNPRE_OLLAMA_MODEL"] = revision
    else:
        bridge = None
    rows = []
    try:
        for case in cases:
            start = perf_counter()
            try:
                result = standalone(case, endpoint) if mode == "standalone" else synpre(case, mode == "hybrid")
            except (ValueError, TimeoutError, OSError, KeyError) as exc:
                result = dict(reply="", status="error", error=str(exc))
            elapsed = perf_counter() - start
            rows.append(dict(**case, **result, seconds=elapsed,
                             correct=grade(case, result["reply"], result["status"])))
            if len(rows) % 8 == 0:
                print(f"{label}: {len(rows)}/{len(cases)}", flush=True)
            temp = mode_path.with_suffix(".tmp")
            temp.write_text(json.dumps(dict(mode=mode, label=label, revision=revision,
                                            starter_available=(ROOT / "curricula/multi/world.json").is_file(),
                                            rows=rows), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temp.replace(mode_path)
    finally:
        if bridge is not None:
            bridge.shutdown()
            bridge.server_close()
    print(Counter(r["status"] for r in rows), flush=True)
    if mode == "native":
        native_controls()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["native", "standalone", "hybrid"])
    parser.add_argument("label", choices=["gemma", "qwen", "gemma_hybrid", "native"])
    parser.add_argument("--endpoint", default="http://127.0.0.1:19281/v1/chat/completions")
    parser.add_argument("--revision", default="current SynPre checkout")
    args = parser.parse_args()
    run(args.mode, args.endpoint, args.label, args.revision)

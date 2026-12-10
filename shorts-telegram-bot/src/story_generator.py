"""Generatore di storie brevi ottimizzate per YouTube Shorts."""

import os
import time
from google import genai
from google.genai import errors


SYSTEM_PROMPT = """Sei uno sceneggiatore esperto di YouTube Shorts virali in italiano.
Scrivi una storia breve (100-135 parole, circa 40-55 secondi di lettura) su un fatto curioso,
divertente, assurdo o sorprendente legato al tema richiesto.

Regole obbligatorie:
1. Inizia con un gancio fortissimo nei primi 2 secondi (es. una domanda shock o un'affermazione curiosa).
2. Usa frasi brevi, ritmate, facili da ascoltare e da leggere nei sottotitoli.
3. Mantieni un tono coinvolgente, naturale, parlato (niente elenchi puntati, niente asterischi, niente emoji).
4. Chiudi con un finale ad effetto o una domanda che stimoli i commenti.
5. Restituisci SOLO il testo da far leggere alla voce narrante, senza titoli né note."""

FALLBACK_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-lite",
)


def generate_story(topic: str, model: str = "gemini-3.5-flash-lite") -> str:
    """Genera una storia breve con Gemini API dato un argomento, con retry e fallback."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY non impostata. Impostala nei Secrets di GitHub o passa --script."
        )

    client = genai.Client(api_key=api_key)
    prompt = f"{SYSTEM_PROMPT}\n\nArgomento richiesto: {topic}"
    models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]

    last_error: Exception | None = None
    for candidate in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=candidate,
                    contents=prompt,
                )
                text = (response.text or "").strip()
                if text:
                    return text
            except (errors.ServerError, errors.ClientError) as exc:
                last_error = exc
                status = getattr(exc, "status_code", None)
                if status in (429, 503) and attempt == 0:
                    time.sleep(3)
                    continue
                break

    raise RuntimeError(f"Impossibile generare la storia con Gemini: {last_error}")

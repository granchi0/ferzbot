"""Generatore di storie brevi ottimizzate per YouTube Shorts."""

import os
from google import genai


SYSTEM_PROMPT = """Sei uno sceneggiatore esperto di YouTube Shorts virali in italiano.
Scrivi una storia breve (100-135 parole, circa 40-55 secondi di lettura) su un fatto curioso,
divertente, assurdo o sorprendente legato al tema richiesto.

Regole obbligatorie:
1. Inizia con un gancio fortissimo nei primi 2 secondi (es. una domanda shock o un'affermazione curiosa).
2. Usa frasi brevi, ritmate, facili da ascoltare e da leggere nei sottotitoli.
3. Mantieni un tono coinvolgente, naturale, parlato (niente elenchi puntati, niente asterischi, niente emoji).
4. Chiudi con un finale ad effetto o una domanda che stimoli i commenti.
5. Restituisci SOLO il testo da far leggere alla voce narrante, senza titoli né note."""


def generate_story(topic: str, model: str = "gemini-3.5-flash-lite") -> str:
    """Genera una storia breve con Gemini API dato un argomento."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY non impostata. Impostala nei Secrets di GitHub o passa --script."
        )

    client = genai.Client(api_key=api_key)
    prompt = f"{SYSTEM_PROMPT}\n\nArgomento richiesto: {topic}"
    response = client.models.generate_content(
        model=model,
        contents=prompt,
    )
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Il modello ha restituito una storia vuota.")
    return text

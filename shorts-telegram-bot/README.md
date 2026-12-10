# YouTube Shorts Telegram Bot + GitHub Actions

Bot Telegram che genera **YouTube Shorts verticali (9:16, 1080x1920)** combinando:
- un video **gameplay** di sfondo (ritagliato in verticale da un punto casuale);
- una **storia breve** curiosa/divertente generata con Gemini (o scritta da te);
- **voce neurale italiana** (`edge-tts`) gratuita;
- **sottotitoli dinamici word-by-word** in stile Shorts/TikTok (`.ass` con parola attiva evidenziata in giallo);
- **rendering FFmpeg su GitHub Actions**, con invio automatico del video finito direttamente nella chat Telegram.

## Architettura

1. Invii `/genera <argomento>` o `/storia <testo>` al bot Telegram.
2. Il bot avvia il workflow GitHub Actions (`generate_short.yml`) passando `topic`/`custom_script` e `chat_id`.
3. GitHub Actions esegue `src/pipeline.py`:
   - genera il testo (con Gemini API se non hai passato `/storia`),
   - sintetizza la voce e i timestamp delle parole con `edge-tts`,
   - crea i sottotitoli `.ass`,
   - unisce gameplay + audio + sottotitoli con `ffmpeg`,
   - invia `output/short.mp4` alla tua chat Telegram tramite Bot API.

## Configurazione rapida

### 1. Crea il repository su GitHub
Carica questa cartella in un repository GitHub (pubblico o privato; per i privati hai 2.000 minuti/mese gratuiti su GitHub Actions).

### 2. Aggiungi i video gameplay
Hai due opzioni:
- **Opzione A (consigliata per repo leggero):** carica uno o più file `.mp4` (es. Minecraft parkour, Subway Surfers, GTA) su una **GitHub Release** o su un URL diretto e imposta la variabile repository `GAMEPLAY_URL` su GitHub (`Settings -> Secrets and variables -> Actions -> Variables`).
- **Opzione B:** metti un file `.mp4` (sotto i 100 MB) dentro `assets/gameplay/`.

### 3. Imposta i Secrets su GitHub
In `Settings -> Secrets and variables -> Actions -> Secrets` aggiungi:
- `TELEGRAM_BOT_TOKEN`: il token del bot ottenuto da `@BotFather`.
- `GEMINI_API_KEY`: chiave API gratuita da Google AI Studio (serve per `/genera`; non serve se usi solo `/storia`).

### 4. Avvia il Bot Telegram
Puoi avviare il bot dal tuo PC (quando ti serve) oppure su un piccolo server/hosting gratuito:

```bash
cd bot
pip install -r requirements.txt
cp .env.example .env
# Compila .env con TELEGRAM_BOT_TOKEN, GITHUB_TOKEN (PAT con permesso Actions: write) e GITHUB_REPO
python telegram_bot.py
```

### Comandi del bot
- `/genera <argomento>` — Genera una storia AI sul tema scelto e crea il video.
- `/storia <testo>` — Usa il tuo testo esatto per voce e sottotitoli.

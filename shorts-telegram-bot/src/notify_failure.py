"""Avvisa la chat quando la generazione cloud non viene completata."""
import os
import requests

def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat = os.environ.get("INPUT_CHAT_ID", "")
    if not token or not chat:
        return
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat, "text": "Il video non è stato completato. Riprova tra qualche minuto. I dettagli sono disponibili nelle esecuzioni GitHub Actions."},
            timeout=30)
        r.raise_for_status()
    except requests.RequestException:
        print("Notifica Telegram non riuscita.")

if __name__ == "__main__":
    main()

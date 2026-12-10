"""Bot Telegram che avvia la GitHub Action per generare e inviare YouTube Shorts."""

import logging
import os
import requests
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
GITHUB_REPO = os.environ["GITHUB_REPO"]  # es. "tuo-utente/shorts-telegram-bot"
GITHUB_WORKFLOW_ID = os.environ.get("GITHUB_WORKFLOW_ID", "generate_short.yml")
GITHUB_REF = os.environ.get("GITHUB_REF", "main")
DEFAULT_VOICE = os.environ.get("DEFAULT_VOICE", "it-IT-DiegoNeural")

ALLOWED_USER_IDS = {
    int(uid.strip())
    for uid in os.environ.get("ALLOWED_USER_IDS", "").split(",")
    if uid.strip()
}


def _is_authorized(user_id: int | None) -> bool:
    if not ALLOWED_USER_IDS:
        return True
    return user_id in ALLOWED_USER_IDS


def trigger_github_action(
    chat_id: int,
    topic: str = "",
    custom_script: str = "",
    voice: str = DEFAULT_VOICE,
) -> None:
    """Chiama l'API workflow_dispatch di GitHub Actions."""
    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}"
        f"/actions/workflows/{GITHUB_WORKFLOW_ID}/dispatches"
    )
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    payload = {
        "ref": GITHUB_REF,
        "inputs": {
            "topic": topic or "una curiosità assurda ma vera",
            "custom_script": custom_script,
            "voice": voice,
            "chat_id": str(chat_id),
        },
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=15)
    resp.raise_for_status()


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_authorized(update.effective_user.id if update.effective_user else None):
        return
    await update.message.reply_text(
        "Ciao! Genero YouTube Shorts (gameplay + voce + sottotitoli) usando GitHub Actions.\n\n"
        "Comandi disponibili:\n"
        "/genera <argomento> - Crea una storia AI sul tema scelto e monta il video\n"
        "/storia <testo> - Usa esattamente il tuo testo come voce narrante\n\n"
        "Esempio: /genera un fatto divertente sui pinguini"
    )


async def genera_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_authorized(update.effective_user.id if update.effective_user else None):
        return

    topic = " ".join(context.args).strip()
    if not topic:
        await update.message.reply_text("Scrivi un argomento dopo /genera.\nEsempio: /genera curiosità sul cervello umano")
        return

    await update.message.reply_text(
        f"Avvio il rendering su GitHub Actions per:\n\"{topic}\"\n\nTi invierò il video qui appena è pronto (circa 1-2 minuti)!"
    )
    try:
        trigger_github_action(chat_id=update.effective_chat.id, topic=topic)
    except Exception as exc:
        logger.exception("Errore avvio GitHub Action")
        await update.message.reply_text(f"Errore nell'avvio della GitHub Action: {exc}")


async def storia_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_authorized(update.effective_user.id if update.effective_user else None):
        return

    script = " ".join(context.args).strip()
    if not script:
        await update.message.reply_text("Incolla il testo della storia dopo /storia.")
        return

    await update.message.reply_text(
        "Avvio il rendering su GitHub Actions con il tuo testo!\nTi invierò il video qui appena è pronto."
    )
    try:
        trigger_github_action(chat_id=update.effective_chat.id, custom_script=script)
    except Exception as exc:
        logger.exception("Errore avvio GitHub Action")
        await update.message.reply_text(f"Errore nell'avvio della GitHub Action: {exc}")


def main() -> None:
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler(["start", "help"], start_cmd))
    app.add_handler(CommandHandler("genera", genera_cmd))
    app.add_handler(CommandHandler("storia", storia_cmd))
    logger.info("Bot avviato in polling...")
    app.run_polling()


if __name__ == "__main__":
    main()

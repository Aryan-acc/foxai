

import json
import requests
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ============================
# Put your tokens here
# ============================
TELEGRAM_TOKEN = '8056506777:AAFdPVRkZHk77LPPeDsHnHLE0WAV1-dRRgw'
OPENROUTER_API_KEY = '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'

# ============================
# OpenRouter settings
# ============================
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "google/gemini-2.5-flash"  # Free model

# ============================
# Chat memory (history per user)
# ============================
chat_history = {}
MAX_HISTORY = 200  # 10 round-trips

# ============================
# /start command
# ============================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    chat_history[user_id] = []

    await update.message.reply_text(
        "Hi! I'm Fox AI bot 🦊\n"
        "How Can I Help You ? \n"
        
    )

# ============================
# /clear command - Clear memory only
# ============================
async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if user_id in chat_history:
        del chat_history[user_id]
    await update.message.reply_text("Memory cleared! You can continue chatting.")

# ============================
# /reset command - Full reset + restart
# ============================
async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    chat_history[user_id] = []

    await update.message.reply_text(
        "Hi! I'm Fox AI bot 🦊\n"
        "How Can I Help You ? \n"
        
    )

# ============================
# Handle messages (with memory + like + wait)
# ============================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.is_bot:
        return

    user_id = update.message.from_user.id
    user_message = update.message
    user_text = user_message.text.strip()
    if not user_text:
        return

    # ===== AUTO LIKE (FIXED) =====
    try:
        await user_message.set_reaction("👀")  # ایموجی واقعی
    except Exception as e:
        print(f"Failed to set reaction: {e}")

    # ===== SEND "Please wait…" =====
    wait_msg = await user_message.reply_text("⌛Please wait…")

    # Initialize memory
    if user_id not in chat_history:
        chat_history[user_id] = []

    # Add user message
    chat_history[user_id].append({"role": "user", "content": user_text})

    # Trim history
    if len(chat_history[user_id]) > MAX_HISTORY:
        chat_history[user_id] = chat_history[user_id][-MAX_HISTORY:]

    # ===== CALL OPENROUTER =====
    try:
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": MODEL_NAME,
            "messages": chat_history[user_id],
            "temperature": 0.7,
            "max_tokens": 1500,
        }

        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            data=json.dumps(payload),
            timeout=60,
        )

        if response.status_code != 200:
            error_msg = response.json().get("error", {}).get("message", "Unknown error")
            await wait_msg.edit_text(f"Error: {error_msg}")
            return

        ai_reply = response.json()["choices"][0]["message"]["content"].strip()

        # Add AI reply to memory
        chat_history[user_id].append({"role": "assistant", "content": ai_reply})

        # Delete "Please wait…" and send answer
        await wait_msg.delete()
        await user_message.reply_text(ai_reply)

    except Exception as e:
        await wait_msg.edit_text("An error occurred. Try again!")
        print(f"Error: {e}")

# ============================
# Run the bot
# ============================
def main():
    print("Bot is starting with auto-like, wait message, and /reset...")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()
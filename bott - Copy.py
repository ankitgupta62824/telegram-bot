import logging
import os
import shutil
import subprocess
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import yt_dlp

TOKEN = "8296262067:AAEOuJhqhvuXdu3LNQN_sgaukiErCdcUdhE"   # 👈 अपना token डाल

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ---------------- FORMAT OPTIONS ----------------

def get_format_options():
    return {
        "Audio MP3": "bestaudio",
        "Video Best": "bestvideo+bestaudio/best",
        "360p": "bestvideo[height<=360]+bestaudio/best",
        "720p": "bestvideo[height<=720]+bestaudio/best",
        "1080p": "bestvideo[height<=1080]+bestaudio/best",
    }

# ---------------- DOWNLOAD ----------------

async def download_media(url, format_code, chat_id, context):
    msg = await context.bot.send_message(chat_id, "⏳ Downloading...")

    user_dir = os.path.join(DOWNLOAD_DIR, str(chat_id))
    os.makedirs(user_dir, exist_ok=True)

    ydl_opts = {
        'outtmpl': os.path.join(user_dir, '%(title)s.%(ext)s'),
        'quiet': True,
        'ffmpeg_location': 'C:/ffmpeg/bin/ffmpeg.exe',
        'format': format_code,
        'merge_output_format': 'mp4',
    }

    # AUDIO PROCESS
    if format_code == "bestaudio":
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3'
        }]

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        files = os.listdir(user_dir)
        if not files:
            raise Exception("File not found after download")

        file_path = os.path.join(user_dir, files[0])

        size = os.path.getsize(file_path)

        # -------- Compress if large --------
        if size > 50 * 1024 * 1024:
            await msg.edit_text("⚠️ File too large, compressing...")

            compressed = file_path.replace(".", "_compressed.")
            cmd = ['ffmpeg', '-i', file_path, '-vcodec', 'libx264', '-crf', '28', compressed]

            subprocess.run(cmd)

            if os.path.exists(compressed):
                file_path = compressed

        await msg.edit_text("📤 Uploading...")

        if file_path.endswith(".mp3"):
            await context.bot.send_audio(chat_id, audio=open(file_path, 'rb'))
        else:
            await context.bot.send_video(chat_id, video=open(file_path, 'rb'), supports_streaming=True)

        await msg.edit_text("✅ Done!")

    except Exception as e:
        print("FULL ERROR:", e)
        logger.error(e)
        await msg.edit_text(f"❌ Error: {e}")

    finally:
        shutil.rmtree(user_dir, ignore_errors=True)

# ---------------- HANDLERS ----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send video link 🎬")

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text

    if not url.startswith("http"):
        await update.message.reply_text("❌ Send valid link")
        return

    context.user_data["url"] = url

    options = get_format_options()

    keyboard = []
    for key in options:
        keyboard.append([InlineKeyboardButton(key, callback_data=key)])

    await update.message.reply_text(
        "Select quality:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    url = context.user_data.get("url")
    selected = query.data

    if not url:
        await query.message.reply_text("❌ Send link again")
        return

    options = get_format_options()
    format_code = options.get(selected)

    await download_media(url, format_code, query.message.chat_id, context)

# ---------------- MAIN ----------------

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_handler(CallbackQueryHandler(button_click))

    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()                                
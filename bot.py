import os
import logging
import subprocess
import requests
from telegram import Update
from telegram.ext import Updater, CommandHandler, CallbackContext

# Read Bot Token from environment
BOT_TOKEN = os.getenv("8265236723:AAEgHSQO2alE_a-0MBBiJBKqg0gJAcsevN8")
WORKDIR = "downloads"
os.makedirs(WORKDIR, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_SEND_BYTES = 49 * 1024 * 1024  # 49 MB safe limit

def run_yt_dlp(url: str, out_template: str, extra_args=None):
    cmd = ["yt-dlp", "-o", out_template]
    if extra_args:
        cmd += extra_args
    cmd.append(url)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return proc.returncode, proc.stdout.decode(), proc.stderr.decode()

def upload_to_transfersh(filepath: str) -> str:
    filename = os.path.basename(filepath)
    url = f"https://transfer.sh/{filename}"
    with open(filepath, "rb") as f:
        r = requests.put(url, data=f)
    if r.status_code in (200, 201):
        return r.text.strip()
    else:
        raise RuntimeError(f"Upload failed: {r.status_code}")

def send_or_link(update: Update, context: CallbackContext, filepath: str, caption: str = ""):
    size = os.path.getsize(filepath)
    if size <= MAX_SEND_BYTES:
        with open(filepath, "rb") as f:
            context.bot.send_document(chat_id=update.effective_chat.id,
                                      document=f,
                                      filename=os.path.basename(filepath),
                                      caption=caption)
    else:
        link = upload_to_transfersh(filepath)
        update.message.reply_text(f"File too large — Download here:\n{link}")

def mp4(update: Update, context: CallbackContext):
    if not context.args:
        update.message.reply_text("Usage: /mp4 <YouTube URL>")
        return
    url = context.args[0]
    update.message.reply_text("Downloading video... please wait ⏳")
    out = os.path.join(WORKDIR, "%(title)s.%(ext)s")
    args = ["-f", "bestvideo+bestaudio/best", "--merge-output-format", "mp4", "--no-playlist", "--restrict-filenames"]
    rc, out_, err = run_yt_dlp(url, out, args)
    if rc != 0:
        update.message.reply_text("Download failed ❌")
        return
    files = sorted([os.path.join(WORKDIR, f) for f in os.listdir(WORKDIR)], key=os.path.getmtime, reverse=True)
    if files:
        send_or_link(update, context, files[0], "🎬 Here’s your MP4")
    else:
        update.message.reply_text("File not found 😞")

def mp3(update: Update, context: CallbackContext):
    if not context.args:
        update.message.reply_text("Usage: /mp3 <YouTube URL>")
        return
    url = context.args[0]
    update.message.reply_text("Downloading audio... please wait ⏳")
    out = os.path.join(WORKDIR, "%(title)s.%(ext)s")
    args = ["-x", "--audio-format", "mp3", "--audio-quality", "0", "--no-playlist", "--restrict-filenames"]
    rc, out_, err = run_yt_dlp(url, out, args)
    if rc != 0:
        update.message.reply_text("Conversion failed ❌")
        return
    files = sorted([os.path.join(WORKDIR, f) for f in os.listdir(WORKDIR)], key=os.path.getmtime, reverse=True)
    if files:
        send_or_link(update, context, files[0], "🎵 Here’s your MP3")
    else:
        update.message.reply_text("File not found 😞")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("Welcome! Use /mp4 or /mp3 followed by YouTube URL.")

def main():
    updater = Updater(token=BOT_TOKEN, use_context=True)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mp4", mp4))
    dp.add_handler(CommandHandler("mp3", mp3))
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()

import asyncio
import logging
import os
import re
from pathlib import Path
from urllib.parse import quote, unquote

import yt_dlp
from telegram import Update, InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import Application, CommandHandler, ContextTypes, InlineQueryHandler, MessageHandler, filters

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ВАЖНО: Токен теперь берется из переменных окружения (настроек Render)
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise Exception("Не найден токен бота! Проверь настройки Environment Variables.")

BOT_USERNAME = "VideosTTTG_bot"
TIKTOK_URL_PATTERN = re.compile(r'https?://(?:www\.|vm\.|vt\.)?tiktok\.com/[^\s]+')

async def download_and_send(update: Update, url: str):
    """Скачивает и отправляет видео"""
    loading = await update.message.reply_text("⏳ Загружаю видео...")
    
    ydl_opts = {
        'format': 'best[ext=mp4]',
        'outtmpl': 'downloads/%(id)s.%(ext)s',
        'quiet': True,
        'no_warnings': True,
    }
    
    Path('downloads').mkdir(exist_ok=True)
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            path = ydl.prepare_filename(info)
        
        await loading.delete()
        await update.message.reply_video(
            video=open(path, 'rb'),
            caption="",
            read_timeout=60,
            write_timeout=60
        )
        Path(path).unlink(missing_ok=True)
    except Exception as e:
        await loading.edit_text(f"❌ Ошибка: {e}")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if not text: return
    match = TIKTOK_URL_PATTERN.search(text)
    if match:
        await download_and_send(update, match.group(0))

async def inline_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.inline_query
    text = query.query.strip()
    match = TIKTOK_URL_PATTERN.search(text) if text else None
    
    if match:
        original_url = match.group(0)
        encoded_url = quote(original_url, safe='')
        magic_link = f"https://t.me/{BOT_USERNAME}?start={encoded_url}"
        
        results = [
            InlineQueryResultArticle(
                id=original_url,
                title="📥 Скачать TikTok видео",
                input_message_content=InputTextMessageContent(magic_link),
                description="Нажми, чтобы открыть бота",
            )
        ]
        await query.answer(results, cache_time=0)
    else:
        results = [
            InlineQueryResultArticle(
                id="help",
                title="🔍 Вставь ссылку на TikTok",
                input_message_content=InputTextMessageContent("Пример: https://vt.tiktok.com/..."),
            )
        ]
        await query.answer(results, cache_time=5)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        encoded_url = context.args[0]
        original_url = unquote(encoded_url)
        if TIKTOK_URL_PATTERN.match(original_url):
            await download_and_send(update, original_url)
            return
    await update.message.reply_text("🎬 Привет! Отправь мне ссылку на TikTok.")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(InlineQueryHandler(inline_query))
    
    logger.info("Бот запущен!")
    app.run_polling(allowed_updates=['message', 'inline_query'])

if __name__ == '__main__':
    main()
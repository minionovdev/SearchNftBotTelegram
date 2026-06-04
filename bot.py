import sys
import subprocess
import os
import re

def install_package(package):
    """Устанавливает пакет через pip, если он отсутствует."""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
    except subprocess.CalledProcessError as e:
        print(f"Ошибка при установке {package}: {e}")
        sys.exit(1)

# Проверяем и при необходимости устанавливаем python-telegram-bot
try:
    from telegram import Update
except ImportError:
    print("Библиотека python-telegram-bot не найдена. Устанавливаю...")
    install_package("python-telegram-bot")
    try:
        from telegram import Update
    except ImportError:
        print("Не удалось импортировать telegram после установки.")
        sys.exit(1)

import random
import logging
from itertools import permutations

from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ---------- НАСТРОЙКИ (можно задать через переменные окружения) ----------
BOT_TOKEN = os.getenv('BOT_TOKEN', 'YOUR BOT TOKEN HERE')          # Токен бота
PROXY_URL = os.getenv('PROXY_URL', None)                          # Прокси (http://... или socks5://...)
CONNECT_TIMEOUT = float(os.getenv('CONNECT_TIMEOUT', 15.0))       # Таймаут соединения
READ_TIMEOUT = float(os.getenv('READ_TIMEOUT', 30.0))             # Таймаут чтения

DEFAULT_PREFIX = 'https://t.me/nft/'              # Если прислали просто число, добавляем этот префикс
MAX_PERMUTATIONS = 50                             # Максимальное число перестановок в ответе
RANDOM_COUNT = 5                                  # Сколько полностью случайных номеров добавить
# ---------------------------------------------------------------------

def extract_model_and_number(text: str):
    """
    Извлекает из ссылки префикс (модель) и номер.
    Возвращает (prefix, number_str) или (None, None) в случае ошибки.
    """
    text = text.strip()

    # Ищем последнее вхождение цифр в строке (жадно)
    match = re.search(r'(\d+)$', text)
    if not match:
        return None, None

    number_str = match.group(1)
    # Всё, что было до этого числа — это префикс (включая возможный дефис, слеш и т.д.)
    prefix = text[:match.start()]
    return prefix, number_str


def generate_permutations(id_str: str):
    """Генерирует список уникальных строк-перестановок цифр."""
    perms = set(''.join(p) for p in permutations(id_str))
    perms = list(perms)
    if len(perms) > MAX_PERMUTATIONS:
        perms = random.sample(perms, MAX_PERMUTATIONS)
    perms.sort(key=lambda x: int(x) if x.isdigit() else 0)
    return perms


def generate_random_ids(length: int, count: int = RANDOM_COUNT):
    """Генерирует случайные строки из цифр заданной длины."""
    return [''.join(random.choices('0123456789', k=length)) for _ in range(count)]


async def start(update: Update, context: CallbackContext):
    await update.message.reply_html(
        "👋 Отправь мне ссылку на Telegram NFT-подарок, например:\n"
        "<code>https://t.me/nft/PEPE-38465</code> или <code>https://t.me/nft/38465</code>\n\n"
        "Я переставлю цифры в номере и пришлю много похожих ссылок с той же моделью."
    )


async def handle_message(update: Update, context: CallbackContext):
    text = update.message.text
    prefix, id_str = extract_model_and_number(text)

    # Если просто число (без префикса), подставляем стандартную ссылку
    if not prefix and id_str:
        prefix = DEFAULT_PREFIX
    elif not id_str:
        await update.message.reply_text(
            "❌ Не удалось найти номер в сообщении. "
            "Отправьте ссылку с цифрами в конце, например: <code>https://t.me/nft/PEPE-12345</code>"
        )
        return

    # Генерация вариантов
    permutations_list = generate_permutations(id_str)
    random_ids = generate_random_ids(len(id_str))

    # Формируем ответ
    lines = [f"🔹 <b>Модель:</b> <code>{prefix}</code> — перестановки номера {id_str}:"]
    for pid in permutations_list:
        full_url = f"{prefix}{pid}"
        lines.append(f'<a href="{full_url}">{pid}</a>')

    lines.append(f"\n🎲 <b>Случайные варианты той же длины:</b>")
    for rid in random_ids:
        full_url = f"{prefix}{rid}"
        lines.append(f'<a href="{full_url}">{rid}</a>')

    reply = "\n".join(lines)
    await update.message.reply_html(reply, disable_web_page_preview=True)


def main():
    builder = Application.builder().token(BOT_TOKEN)
    builder.connect_timeout(CONNECT_TIMEOUT).read_timeout(READ_TIMEOUT)

    if PROXY_URL:
        logger.info(f"Используется прокси: {PROXY_URL}")
        builder.proxy(PROXY_URL)

    app = builder.build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info('Бот запущен...')
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()

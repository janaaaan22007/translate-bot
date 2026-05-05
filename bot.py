import telebot
from telebot import types
from deep_translator import GoogleTranslator
from config import TOKEN
import json
import os

bot = telebot.TeleBot(TOKEN)

HISTORY_FILE = "history.json"

# 10 популярных языков
LANGUAGES = {
    "🇷🇺 Русский": "ru",
    "🇬🇧 Английский": "en",
    "🇩🇪 Немецкий": "de",
    "🇫🇷 Французский": "fr",
    "🇪🇸 Испанский": "es",
    "🇮🇹 Итальянский": "it",
    "🇨🇳 Китайский": "zh-CN",
    "🇯🇵 Японский": "ja",
    "🇸🇦 Арабский": "ar",
    "🇹🇷 Турецкий": "tr",
}

# Хранение состояния пользователя
user_state = {}  # user_id: "choosing_from" / "choosing_to" / "translating"
user_lang = {}   # user_id: {"from": "ru", "to": "en", "from_name": "...", "to_name": "..."}

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def get_main_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("🌐 Выбрать языки")
    keyboard.add("📋 История", "🗑️ Очистить", "❓ Помощь")
    return keyboard

def get_lang_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for lang in LANGUAGES.keys():
        keyboard.add(lang)
    keyboard.add("⬅️ Назад")
    return keyboard

# /start
@bot.message_handler(commands=["start"])
def start(message):
    user_id = str(message.chat.id)
    user_state[user_id] = "translating"
    user_lang[user_id] = {"from": "auto", "to": "ru", "from_name": "Авто", "to_name": "Русский"}
    bot.send_message(message.chat.id,
        "👋 Привет! Я бот-переводчик *Translate Bot*\n\n"
        "По умолчанию перевожу с любого языка на 🇷🇺 Русский.\n"
        "Нажми *🌐 Выбрать языки* чтобы выбрать свою пару!\n\n"
        "Или просто напиши текст — переведу! ✏️",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

# Помощь
@bot.message_handler(func=lambda m: m.text == "❓ Помощь")
def help_cmd(message):
    bot.send_message(message.chat.id,
        "📖 *Как пользоваться:*\n\n"
        "1️⃣ Нажми *🌐 Выбрать языки*\n"
        "2️⃣ Выбери язык С которого переводить\n"
        "3️⃣ Выбери язык НА который переводить\n"
        "4️⃣ Пиши текст — получай перевод!\n\n"
        "🌍 *Доступные языки:*\n"
        "🇷🇺 Русский, 🇬🇧 Английский, 🇩🇪 Немецкий\n"
        "🇫🇷 Французский, 🇪🇸 Испанский, 🇮🇹 Итальянский\n"
        "🇨🇳 Китайский, 🇯🇵 Японский, 🇸🇦 Арабский, 🇹🇷 Турецкий\n\n"
        "📋 История — последние 10 переводов\n"
        "🗑️ Очистить — удалить историю",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

# История
@bot.message_handler(func=lambda m: m.text == "📋 История")
def history_cmd(message):
    user_id = str(message.chat.id)
    history = load_history()
    user_history = history.get(user_id, [])
    if not user_history:
        bot.send_message(message.chat.id, "📭 История пуста.")
        return
    text = "📋 *Твоя история переводов:*\n\n"
    for i, entry in enumerate(user_history[-10:], 1):
        text += f"{i}. {entry['original']} → {entry['translation']}\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# Очистить историю
@bot.message_handler(func=lambda m: m.text == "🗑️ Очистить")
def clear_cmd(message):
    user_id = str(message.chat.id)
    history = load_history()
    history[user_id] = []
    save_history(history)
    bot.send_message(message.chat.id, "🗑️ История очищена!")

# Выбрать языки — шаг 1 (выбор языка С которого)
@bot.message_handler(func=lambda m: m.text == "🌐 Выбрать языки")
def choose_from(message):
    user_id = str(message.chat.id)
    user_state[user_id] = "choosing_from"
    bot.send_message(message.chat.id,
        "1️⃣ Выбери язык *С которого* переводить:",
        parse_mode="Markdown",
        reply_markup=get_lang_keyboard()
    )

# Назад
@bot.message_handler(func=lambda m: m.text == "⬅️ Назад")
def go_back(message):
    user_id = str(message.chat.id)
    user_state[user_id] = "translating"
    bot.send_message(message.chat.id, "Главное меню 👇", reply_markup=get_main_keyboard())

# Обработка выбора языка
@bot.message_handler(func=lambda m: m.text in LANGUAGES)
def choose_lang(message):
    user_id = str(message.chat.id)
    state = user_state.get(user_id, "translating")
    lang_code = LANGUAGES[message.text]
    lang_name = message.text

    if state == "choosing_from":
        if user_id not in user_lang:
            user_lang[user_id] = {}
        user_lang[user_id]["from"] = lang_code
        user_lang[user_id]["from_name"] = lang_name
        user_state[user_id] = "choosing_to"
        bot.send_message(message.chat.id,
            f"✅ С: *{lang_name}*\n\n2️⃣ Теперь выбери язык *НА который* переводить:",
            parse_mode="Markdown",
            reply_markup=get_lang_keyboard()
        )

    elif state == "choosing_to":
        user_lang[user_id]["to"] = lang_code
        user_lang[user_id]["to_name"] = lang_name
        user_state[user_id] = "translating"
        from_name = user_lang[user_id]["from_name"]
        bot.send_message(message.chat.id,
            f"✅ Выбрано: *{from_name}* → *{lang_name}*\n\nТеперь напиши текст — переведу! ✏️",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

# Перевод
@bot.message_handler(func=lambda message: True)
def translate(message):
    user_id = str(message.chat.id)
    text = message.text

    if len(text.strip()) == 0:
        bot.send_message(message.chat.id, "⚠️ Текст пустой!")
        return
    if len(text) > 2000:
        bot.send_message(message.chat.id, "⚠️ Слишком длинный текст! Максимум 2000 символов.")
        return

    langs = user_lang.get(user_id, {"from": "auto", "to": "ru"})
    src = langs.get("from", "auto")
    tgt = langs.get("to", "ru")

    try:
        translated = GoogleTranslator(source=src, target=tgt).translate(text)
        bot.send_message(message.chat.id,
            f"🌐 *Оригинал:* {text}\n"
            f"✏️ *Перевод:* {translated}",
            parse_mode="Markdown"
        )
        history = load_history()
        if user_id not in history:
            history[user_id] = []
        history[user_id].append({"original": text, "translation": translated})
        save_history(history)
    except Exception:
        bot.send_message(message.chat.id, "❌ Ошибка при переводе. Попробуй ещё раз.")

# Запуск
print("Бот запущен!")
bot.infinity_polling(timeout=10, long_polling_timeout=5)
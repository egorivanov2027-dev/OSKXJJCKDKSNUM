import telebot
import requests
from telebot import types
from datetime import datetime, timedelta

BOT_TOKEN = "8479339676:AAEyPG_VIjXSyleGUuNQHui3X_jILSBaGVs"
CHANNEL_ID = "-1002590130150"
SUPPORT_LINK = "https://t.me/vkinclude"
ADMIN_ID = 69198496

KEYS = [
    ["b320099c8fb40234725d907f7a127ef3c61b08e2", "2c5f9ef3270351c6d03784fde35faede7984c706"],
    ["0978655401dc752228f637390a72e3dbef6756a5", "1f52da3ca2208bb34006f1fe7faa770ef674d58a"],
]

current_key_index = 0
users = {}
waiting_phone = set()  # Юзеры которые ждут ввода номера
FREE_REQUESTS = 1
BONUS_REQUESTS = 1
BONUS_INTERVAL = timedelta(hours=24)

bot = telebot.TeleBot(BOT_TOKEN)

def get_current_keys():
    return KEYS[current_key_index]

def switch_to_next_key():
    global current_key_index
    if current_key_index < len(KEYS) - 1:
        current_key_index += 1
        return True
    return False

def is_subscribed(user_id):
    if user_id == ADMIN_ID:
        return True
    try:
        member = bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

def get_user(user_id):
    if user_id not in users:
        users[user_id] = {
            "joined_at": datetime.now(),
            "requests_left": FREE_REQUESTS,
            "bonus_at": datetime.now() + BONUS_INTERVAL
        }
    return users[user_id]

def get_user_by_id(user_id):
    if user_id not in users:
        users[user_id] = {
            "joined_at": datetime.now(),
            "requests_left": 0,
            "bonus_at": datetime.now() + BONUS_INTERVAL
        }
    return users[user_id]

def check_bonus(user):
    if datetime.now() >= user["bonus_at"]:
        user["requests_left"] += BONUS_REQUESTS
        user["bonus_at"] = datetime.now() + BONUS_INTERVAL

def format_duration(dt):
    diff = datetime.now() - dt
    days = diff.days
    hours, rem = divmod(diff.seconds, 3600)
    minutes = rem // 60
    if days > 0:
        return f"{days} д. {hours} ч."
    elif hours > 0:
        return f"{hours} ч. {minutes} мин."
    else:
        return f"{minutes} мин."

def format_timer(dt):
    diff = dt - datetime.now()
    if diff.total_seconds() <= 0:
        return "доступен сейчас!"
    hours, rem = divmod(int(diff.total_seconds()), 3600)
    minutes = rem // 60
    seconds = rem % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def main_menu(message):
    user = get_user(message.from_user.id)
    check_bonus(user)
    name = message.from_user.first_name or message.from_user.username or "Пользователь"

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🔍 Проверить номер", callback_data="check"),
        types.InlineKeyboardButton("📖 Примеры", callback_data="examples")
    )
    markup.add(types.InlineKeyboardButton("👤 Мой аккаунт", callback_data="account"))
    markup.add(
        types.InlineKeyboardButton("💳 Купить запросы", url=SUPPORT_LINK),
        types.InlineKeyboardButton("🆘 Поддержка", url=SUPPORT_LINK)
    )
    if message.from_user.id == ADMIN_ID:
        markup.add(types.InlineKeyboardButton("⚙️ Админка", callback_data="admin"))

    bot.send_message(message.chat.id,
        f"👋 Добро пожаловать, *{name}*!\n\n"
        f"Я помогу проверить любой номер телефона 📱\n"
        f"Узнаю оператора, регион и страну.",
        parse_mode="Markdown",
        reply_markup=markup
    )

# ========== СТАРТ ==========

@bot.message_handler(commands=['start'])
def start(message):
    waiting_phone.discard(message.from_user.id)
    if not is_subscribed(message.from_user.id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 Подписаться на канал", url="https://t.me/+rJjA9cFAPMs3ZmVi"))
        markup.add(types.InlineKeyboardButton("✅ Я подписался", callback_data="check_sub"))
        bot.send_message(message.chat.id,
            "👋 Привет!\n\n"
            "Для использования бота необходимо подписаться на наш канал 📢\n\n"
            "После подписки нажми *«Я подписался»* ✅",
            parse_mode="Markdown",
            reply_markup=markup
        )
    else:
        get_user(message.from_user.id)
        main_menu(message)

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub(call):
    if is_subscribed(call.from_user.id):
        bot.answer_callback_query(call.id, "✅ Подписка подтверждена!")
        bot.delete_message(call.message.chat.id, call.message.message_id)
        get_user(call.from_user.id)
        main_menu(call.message)
    else:
        bot.answer_callback_query(call.id, "❌ Вы ещё не подписались!", show_alert=True)

# ========== МЕНЮ ==========

@bot.callback_query_handler(func=lambda call: call.data == "check")
def check_btn(call):
    user = get_user(call.from_user.id)
    check_bonus(user)
    is_admin = call.from_user.id == ADMIN_ID

    if not is_admin and user["requests_left"] <= 0:
        timer = format_timer(user["bonus_at"])
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💳 Купить запросы", url=SUPPORT_LINK))
        markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back"))
        bot.edit_message_text(
            f"❌ *У вас закончились запросы!*\n\n"
            f"🎁 Бонусный запрос через: *{timer}*\n\n"
            f"Купите запросы чтобы продолжить.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )
        return

    waiting_phone.add(call.from_user.id)
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back"))
    bot.edit_message_text(
        "📱 Введите номер телефона для проверки:\n\n"
        "Например: *+79991234567*",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "back")
def go_back(call):
    waiting_phone.discard(call.from_user.id)
    bot.delete_message(call.message.chat.id, call.message.message_id)
    main_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data == "account")
def account(call):
    user = get_user(call.from_user.id)
    check_bonus(user)
    duration = format_duration(user["joined_at"])
    timer = format_timer(user["bonus_at"])
    requests_text = "∞ (Админ)" if call.from_user.id == ADMIN_ID else f"{user['requests_left']} шт."

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back"))

    bot.edit_message_text(
        f"👤 *Мой аккаунт*\n\n"
        f"▸ ID: `{call.from_user.id}`\n"
        f"▸ Вы с нами уже: *{duration}*\n"
        f"▸ Доступно запросов: *{requests_text}*\n\n"
        f"🎁 Ваш бонус будет через: *{timer}*",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "examples")
def examples(call):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back"))
    bot.edit_message_text(
        "📖 *Примеры использования*\n\n"
        "Введите номер телефона в формате:\n"
        "▸ *+79991234567* (Россия)\n"
        "▸ *+380991234567* (Украина)\n"
        "▸ *+1234567890* (США и др.)\n\n"
        "Бот автоматически определит оператора, регион и страну 🌍",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ========== АДМИНКА ==========

@bot.callback_query_handler(func=lambda call: call.data == "admin")
def admin_panel(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ Нет доступа!", show_alert=True)
        return
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("➕ Выдать запросы", callback_data="admin_give"),
        types.InlineKeyboardButton("🔎 Инфо о юзере", callback_data="admin_info")
    )
    markup.add(types.InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"))
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back"))
    bot.edit_message_text(
        f"⚙️ *Админ панель*\n\n"
        f"👥 Всего пользователей: *{len(users)}*\n"
        f"🔑 Активный ключ: *#{current_key_index + 1} из {len(KEYS)}*",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_stats")
def admin_stats(call):
    if call.from_user.id != ADMIN_ID:
        return
    total_requests = sum(u["requests_left"] for u in users.values())
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="admin"))
    bot.edit_message_text(
        f"📊 *Статистика*\n\n"
        f"👥 Всего юзеров: *{len(users)}*\n"
        f"🔢 Суммарно запросов: *{total_requests}*\n"
        f"🔑 Активный ключ: *#{current_key_index + 1} из {len(KEYS)}*",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_give")
def admin_give(call):
    if call.from_user.id != ADMIN_ID:
        return
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="admin"))
    bot.edit_message_text(
        "➕ *Выдать запросы*\n\n"
        "Напиши в чат:\n"
        "`/give ID количество`\n\n"
        "Пример: `/give 123456789 5`",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_info")
def admin_info_btn(call):
    if call.from_user.id != ADMIN_ID:
        return
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="admin"))
    bot.edit_message_text(
        "🔎 *Инфо о юзере*\n\n"
        "Напиши в чат:\n"
        "`/info ID`\n\n"
        "Пример: `/info 123456789`",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.message_handler(commands=['give'])
def give_requests(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        parts = message.text.split()
        target_id = int(parts[1])
        amount = int(parts[2])
        user = get_user_by_id(target_id)
        user["requests_left"] += amount
        bot.send_message(message.chat.id,
            f"✅ Выдано *{amount}* запросов юзеру `{target_id}`\n"
            f"Теперь у него: *{user['requests_left']}* запросов",
            parse_mode="Markdown"
        )
        try:
            bot.send_message(target_id,
                f"🎁 Вам выдано *{amount}* запросов!\n"
                f"Доступно: *{user['requests_left']}* запросов",
                parse_mode="Markdown"
            )
        except:
            pass
    except:
        bot.send_message(message.chat.id, "❌ Формат: /give ID количество")

@bot.message_handler(commands=['info'])
def info_user(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        parts = message.text.split()
        target_id = int(parts[1])
        if target_id not in users:
            bot.send_message(message.chat.id, "❌ Юзер не найден в базе")
            return
        user = users[target_id]
        bot.send_message(message.chat.id,
            f"🔎 *Инфо о юзере*\n\n"
            f"▸ ID: `{target_id}`\n"
            f"▸ С нами: *{format_duration(user['joined_at'])}*\n"
            f"▸ Запросов: *{user['requests_left']}*\n"
            f"▸ Бонус через: *{format_timer(user['bonus_at'])}*",
            parse_mode="Markdown"
        )
    except:
        bot.send_message(message.chat.id, "❌ Формат: /info ID")

# ========== ПРОВЕРКА НОМЕРА ==========

@bot.message_handler(func=lambda m: True)
def handle_message(message):
    global current_key_index

    # Если не ждём номер от этого юзера — игнорируем
    if message.from_user.id not in waiting_phone:
        return

    if not is_subscribed(message.from_user.id):
        waiting_phone.discard(message.from_user.id)
        start(message)
        return

    phone = message.text.strip()
    is_admin = message.from_user.id == ADMIN_ID
    user = get_user(message.from_user.id)
    check_bonus(user)

    # Проверяем лимит ДО всего
    if not is_admin and user["requests_left"] <= 0:
        timer = format_timer(user["bonus_at"])
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💳 Купить запросы", url=SUPPORT_LINK))
        bot.send_message(message.chat.id,
            f"❌ *У вас закончились запросы!*\n\n"
            f"🎁 Бонусный запрос через: *{timer}*",
            parse_mode="Markdown",
            reply_markup=markup
        )
        return

    if not phone.startswith('+'):
        bot.send_message(message.chat.id,
            "❌ Номер должен начинаться с *+*\nПример: *+79991234567*",
            parse_mode="Markdown"
        )
        return

    waiting_phone.discard(message.from_user.id)
    msg = bot.send_message(message.chat.id, "🔍 Проверяю...")

    while True:
        api_key, secret_key = get_current_keys()
        try:
            response = requests.post(
                "https://cleaner.dadata.ru/api/v1/clean/phone",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Token {api_key}",
                    "X-Secret": secret_key
                },
                json=[phone]
            )

            if response.status_code == 403:
                if switch_to_next_key():
                    continue
                else:
                    bot.edit_message_text("⚠️ Сервис временно недоступен, попробуйте позже.",
                        chat_id=msg.chat.id, message_id=msg.message_id)
                    return

            data = response.json()[0]
            qc = data.get("qc")

            markup = types.InlineKeyboardMarkup()
            markup.add(
                types.InlineKeyboardButton("🔍 Проверить ещё", callback_data="check"),
                types.InlineKeyboardButton("🏠 Меню", callback_data="back")
            )

            if qc == 2:
                bot.edit_message_text(
                    "📱\n"
                    "▸ Симка активна: *❌ Нет*\n"
                    "▸ Номер не существует или недействителен",
                    chat_id=msg.chat.id,
                    message_id=msg.message_id,
                    parse_mode="Markdown",
                    reply_markup=markup
                )
                return

            phone_out = data.get("phone", phone)
            provider = data.get("provider", "Неизвестно")
            region = data.get("region", "")
            city = data.get("city", "")
            country = data.get("country", "Неизвестно")
            region_line = f"{region}, {city}" if city else region if region else "Неизвестно"

            # Списываем запрос только после успешного ответа
            if not is_admin:
                user["requests_left"] -= 1

            requests_left_text = "∞" if is_admin else user["requests_left"]

            bot.edit_message_text(
                f"📱\n"
                f"▸ Телефон: `{phone_out}`\n"
                f"▸ Оператор: *{provider}*\n"
                f"▸ Регион: *{region_line}*\n"
                f"▸ Страна: *{country}*\n"
                f"▸ Симка активна: *✅ Да*\n\n"
                f"💡 Осталось запросов: *{requests_left_text}*",
                chat_id=msg.chat.id,
                message_id=msg.message_id,
                parse_mode="Markdown",
                reply_markup=markup
            )
            return

        except Exception as e:
            bot.edit_message_text(f"⚠️ Ошибка: {str(e)}",
                chat_id=msg.chat.id, message_id=msg.message_id)
            return

print("Бот запущен...")
bot.polling(none_stop=True)

import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from datetime import datetime

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "8458048447:AAG2ZqNy6x0tIiqJFN3FujfxwwphlSPXORM"
API_URL = "http://127.0.0.1:8000"
ADMIN_ID = 8440784460 # Вставь свой ID


async def start(update: Update, context):
    keyboard = [
        [InlineKeyboardButton("📝 Новая заявка", callback_data="new_lead")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "🏆 **CRM PRO Бот**\n\n"
        "Отправляй заявки и управляй клиентами!\n\n"
        "📌 **Быстрые команды:**\n"
        "/stats - статистика\n"
        "/leads - список заявок\n"
        "/help - помощь",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )


async def stats(update: Update, context):
    try:
        response = requests.get(f"{API_URL}/stats")
        if response.status_code == 200:
            data = response.json()

            # Формируем красивую статистику
            message = f"""
📊 **СТАТИСТИКА CRM**

📝 Всего заявок: `{data['total']}`
🟢 Новые: `{data['new']}`
🔵 В работе: `{data['processed']}`

📈 **Активность за 7 дней:**
"""
            for day in data['daily'][:5]:
                message += f"\n• {day['date']}: {day['count']} заявок"

            await update.message.reply_text(message, parse_mode='Markdown')
        else:
            await update.message.reply_text("❌ Ошибка получения статистики")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def leads_list(update: Update, context):
    """Показать последние 5 заявок"""
    try:
        response = requests.get(f"{API_URL}/leads")
        if response.status_code == 200:
            leads = response.json()

            if not leads:
                await update.message.reply_text("📭 Пока нет ни одной заявки")
                return

            message = "📋 **Последние заявки:**\n\n"
            for lead in leads[:5]:
                status_emoji = "🟢" if lead['status'] == 'new' else "🔵"
                message += f"{status_emoji} #{lead['id']} {lead['name']} - {lead['phone']}\n"
                message += f"   ⏰ {lead['created_at']}\n\n"

            keyboard = [[InlineKeyboardButton("🔄 Обновить", callback_data="refresh_leads")]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(message, parse_mode='Markdown', reply_markup=reply_markup)
    except:
        await update.message.reply_text("❌ Ошибка подключения к API")


async def handle_message(update: Update, context):
    text = update.message.text

    if "," not in text:
        await update.message.reply_text(
            "❌ **Формат:** Имя, Телефон\n"
            "📌 **Пример:** Максим, 89001234567",
            parse_mode='Markdown'
        )
        return

    name, phone = text.split(",", 1)
    name = name.strip()
    phone = phone.strip()

    if not name or len(phone) < 6:
        await update.message.reply_text("❌ Ошибка: имя не пустое, телефон ≥6 символов")
        return

    try:
        response = requests.post(f"{API_URL}/lead", json={"name": name, "phone": phone})

        if response.status_code == 200:
            data = response.json()
            message = (
                f"✅ **Заявка #{data['id']} принята!**\n\n"
                f"👤 Имя: {data['name']}\n"
                f"📱 Телефон: {data['phone']}\n"
                f"⏰ Время: {data['created_at']}\n"
                f"📌 Статус: {data['status']}"
            )
            await update.message.reply_text(message, parse_mode='Markdown')

            # Уведомление админу
            if ADMIN_ID:
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=f"🔔 Новая заявка #{data['id']}\nИмя: {name}\nТелефон: {phone}"
                )
        else:
            await update.message.reply_text("❌ Ошибка сервера")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def button_callback(update: Update, context):
    query = update.callback_query
    await query.answer()

    if query.data == "stats":
        await stats(update, context)
    elif query.data == "new_lead":
        await query.message.reply_text("📝 Отправь заявку в формате:\n`Имя, Телефон`", parse_mode='Markdown')
    elif query.data == "help":
        await help_command(update, context)
    elif query.data == "refresh_leads":
        await leads_list(update, context)


async def help_command(update: Update, context):
    await update.message.reply_text(
        "📚 **Команды бота:**\n\n"
        "/start - главное меню\n"
        "/stats - статистика заявок\n"
        "/leads - список заявок\n"
        "/help - помощь\n\n"
        "📝 **Формат заявки:**\n"
        "Максим, 89001234567\n\n"
        "✅ **Требования:**\n"
        "• Имя не пустое\n"
        "• Телефон минимум 6 символов",
        parse_mode='Markdown'
    )


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("leads", leads_list))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_callback))

    print("🚀 Бот запущен с новой версией API!")
    print("📊 База данных SQLite активна")
    app.run_polling()


if __name__ == "__main__":
    main()
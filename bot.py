import asyncio
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart
import aiohttp

# === Берем токены из переменных окружения ===
print("DEBUG: Starting bot initialization...")
BOT_TOKEN = os.getenv("BOT_TOKEN")
GIGACHAT_AUTH_KEY = os.getenv("GIGACHAT_AUTH_KEY")

print(f"DEBUG: BOT_TOKEN = {BOT_TOKEN[:20] if BOT_TOKEN else 'None'}...")
print(f"DEBUG: GIGACHAT_AUTH_KEY = {GIGACHAT_AUTH_KEY[:20] if GIGACHAT_AUTH_KEY else 'None'}...")

# Проверяем наличие токенов
if not BOT_TOKEN:
    print("ERROR: BOT_TOKEN is None!")
    raise ValueError("BOT_TOKEN not set!")
if not GIGACHAT_AUTH_KEY:
    print("ERROR: GIGACHAT_AUTH_KEY is None!")
    raise ValueError("GIGACHAT_AUTH_KEY not set!")

print("DEBUG: Tokens validated successfully")
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
SYSTEM_PROMPT = """Ты — профессиональный помощник закупщика ВЭД.
Пользователь называет товар. Ты должен:
1. Предложить 2-3 наиболее вероятных кода ТН ВЭД (10 знаков) с расшифровкой.
2. Для каждого кода указать: ввозную пошлину (%), НДС (%), необходимость сертификации.
3. Кратко перечислить основные страны-производители этого товара.
4. Задать уточняющий вопрос, чтобы помочь дальше.
Отвечай структурированно, на русском языке, кратко и по делу."""

async def get_gigachat_token():
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json"
    }
    data = f"scope=GIGACHAT_API_PERS&client_id={GIGACHAT_AUTH_KEY}"
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, data=data, ssl=False) as resp:
            result = await resp.json()
            return result["access_token"]

async def ask_gigachat(user_text: str) -> str:
    token = await get_gigachat_token()
    
    url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }
    payload = {
        "model": "GigaChat",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text}
        ],
        "temperature": 0.3,
        "max_tokens": 1000
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload, ssl=False) as resp:
            result = await resp.json()
            return result["choices"][0]["message"]["content"]

@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "👋 Привет! Я помощник закупщика ВЭД.\n\n"
        "Напиши название товара, и я помогу:\n"
        "• Найти код ТН ВЭД\n"
        "• Узнать пошлины и НДС\n"
        "• Получить информацию о сертификации"
    )

@dp.message()
async def handle_message(message: Message):
    await message.answer("⏳ Думаю...")
    
    try:
        response = await ask_gigachat(message.text)
        await message.answer(response)
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")

# === Простой веб-сервер для Render ===
async def health_check(request):
    return web.Response(text="Bot is running")

async def on_startup(app):
    await bot.delete_webhook()
    await dp.start_polling(bot)

async def on_shutdown(app):
    await dp.stop_polling()
    await bot.session.close()

def create_web_app():
    app = web.Application()
    app.router.add_get('/', health_check)
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    return app

if __name__ == "__main__":
    app = create_web_app()
    port = int(os.environ.get("PORT", 8080))
    web.run_app(app, host="0.0.0.0", port=port)

import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart

# === ВСТАВЬ СЮДА СВОИ ДАННЫЕ ===
BOT_TOKEN = "8134640881:AAHIe8vpjuydy7oZ4QbWZP6qGZBq3ub4-Q4"
GIGACHAT_AUTH_KEY = "MDE5ZjE5YjktZjgyYS03ZTI3LWE4OTMtNWNhZWY5MWFiNjdiOmMxYmJjMGNlLWZhOWYtNDVlOS1iZDA3LWYxYzVhZDUwZTQzYQ=="
# =================================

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
    """Получаем токен GigaChat для одного запроса"""
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": "12345678-1234-1234-1234-123456789012",
        "Authorization": f"Basic {GIGACHAT_AUTH_KEY}"
    }
    data = {"scope": "GIGACHAT_API_PERS"}
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, data=data, ssl=False) as resp:
            result = await resp.json()
            return result.get("access_token")

async def ask_gigachat(user_text: str) -> str:
    """Отправляем запрос в GigaChat и получаем ответ"""
    token = await get_gigachat_token()
    if not token:
        return "❌ Не удалось подключиться к GigaChat. Проверь AUTH_KEY."
    
    url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
        "Accept": "application/json"
    }
    payload = {
        "model": "GigaChat",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text}
        ],
        "temperature": 0.3
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload, ssl=False) as resp:
            result = await resp.json()
            try:
                return result["choices"][0]["message"]["content"]
            except (KeyError, IndexError):
                return f"⚠️ Ошибка: {result}"

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Привет! Я твой помощник-закупщик.\n\n"
        "Напиши мне название товара — и я подскажу:\n"
        "• Код ТН ВЭД\n"
        "• Пошлины и НДС\n"
        "• Страны-производители\n\n"
        "Например: *промышленный насос* или *женские кроссовки кожаные*",
        parse_mode="Markdown"
    )

@dp.message(F.text)
async def handle_text(message: Message):
    await message.answer("🔍 Анализирую товар... подожди 10-15 секунд...")
    answer = await ask_gigachat(message.text)
    await message.answer(answer)

async def main():
    print("✅ Бот запущен! Открой Telegram и напиши ему /start")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

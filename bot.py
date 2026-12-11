import asyncio
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Токен не найден! Проверь файл .env")

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

class QuizState(StatesGroup):
    in_progress = State()

QUESTIONS = [
    {
        "question": "В каком году произошло Крещение Руси?",
        "options": {"862 год": "opt_862", "988 год": "opt_988", "1054 год": "opt_1054"},
        "correct": "opt_988"
    },
    {
        "question": "Кто написал 'Войну и мир'?",
        "options": {"Достоевский": "opt_dost", "Толстой": "opt_tolst", "Чехов": "opt_chekh"},
        "correct": "opt_tolst"
    },
    {
        "question": "Столица Древней Руси?",
        "options": {"Новгород": "opt_nov", "Киев": "opt_kiev", "Москва": "opt_msk"},
        "correct": "opt_kiev"
    }
]

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.update_data(current_question=0, score=0)
    await state.set_state(QuizState.in_progress)
    await send_question(message, state)

async def send_question(target, state: FSMContext):
    data = await state.get_data()
    q_index = data["current_question"]
    
    if q_index >= len(QUESTIONS):
        await show_results(target, state)
        return
    
    q = QUESTIONS[q_index]
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text, callback_data=cb)]
        for text, cb in q["options"].items()
    ])
    
    text = f"📜 Вопрос {q_index + 1} из {len(QUESTIONS)}:\n\n{q['question']}"
    
    if isinstance(target, types.Message):
        await target.answer(text, reply_markup=keyboard)
    else:
        await target.message.edit_text(text, reply_markup=keyboard)

@dp.callback_query(F.data.startswith("opt_"), QuizState.in_progress)
async def check_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    q_index = data["current_question"]
    q = QUESTIONS[q_index]
    
    correct_text = [text for text, cb in q["options"].items() if cb == q["correct"]][0]
    
    if callback.data == q["correct"]:
        await state.update_data(score=data["score"] + 1)
        result = "✅ Правильно!"
    else:
        result = f"❌ Неверно!\nПравильный ответ: {correct_text}"
    
    await callback.message.edit_text(f"{result}\n\n⏳ Следующий вопрос через 2 секунды...")
    await callback.answer()
    
    await asyncio.sleep(2)
    await state.update_data(current_question=q_index + 1)
    await send_question(callback, state)

async def show_results(target, state: FSMContext):
    data = await state.get_data()
    score = data["score"]
    total = len(QUESTIONS)
    
    text = f"🏁 Тест завершен!\n\n🏆 Твой результат: {score} из {total}"
    
    if isinstance(target, types.Message):
        await target.answer(text)
    else:
        await target.message.edit_text(text)
    
    await state.clear()

async def main():
    print("Бот запущен и работает!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот выключен")
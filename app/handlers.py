from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timedelta
import re
import app.keyboards as kb
import app.database.requests as rq


router = Router()
scheduler = AsyncIOScheduler(timezone="Europe/Moscow")

user_data = {}


def get_user_data(user_id: int) -> dict:
    if user_id not in user_data:
        user_data[user_id] = {
            "frequency": "Не выбрана",
            "country": "Не выбрана",
            "day": None,
            "category_id": None
        }
    return user_data[user_id]


def clean_text(text: str) -> str:
    if not text:
        return text
    
    text = re.sub(r'https?://\S+|www\.\S+', '', text)
    
    cleaned_lines = []
    for line in text.split('\n'):
        line = re.sub(r'[^\w\sа-яА-ЯёЁ,!?;:"\'\-\.]', '', line, flags=re.UNICODE)
        line = line.replace('_', '')
        line = re.sub(r'\s+([,.!?;:"\'\-])', r'\1', line)
        line = re.sub(r'([,.!?;:"\'\-])\s+', r'\1 ', line)
        cleaned_lines.append(line.strip())
    
    return '\n'.join(cleaned_lines)


async def send_weekly_message(bot: Bot, chat_id: int, category_id: int):
    user_info = get_user_data(chat_id)
    if user_info['category_id'] != category_id:
        return

    now = datetime.now()
    if user_info['frequency'] == "Ежедневно":
        start_date = now - timedelta(days=1)
        end_date = now
    else:  
        start_date = now - timedelta(weeks=1)
        end_date = now
    
    posts = await rq.get_category_item(category_id, start_date, end_date)
    for post in posts:
        await bot.send_message(chat_id, clean_text(post.text))


async def update_scheduler(bot: Bot, user_id: int):
    user_info = get_user_data(user_id)
    
    for job in scheduler.get_jobs():
        if job.kwargs.get('chat_id') == user_id:
            job.remove()
    
    if user_info['category_id']:
        if user_info['frequency'] == "Ежедневно":
            await bot.send_message(user_id, "<b>Отправка новостей за последние 24 часа...</b>", parse_mode="HTML")
            scheduler.add_job(
                send_weekly_message,
                trigger=CronTrigger(
                    hour=datetime.now().hour, 
                    minute=datetime.now().minute,
                    second=(datetime.now() + timedelta(seconds=10)).time().second
                ),
                kwargs={"bot": bot, "chat_id": user_id, "category_id": user_info['category_id']},
                id=f"user_{user_id}_post" 
            )
        else:
            scheduler.add_job(
                send_weekly_message,
                trigger=CronTrigger(
                    day_of_week=user_info['day'] if user_info['day'] else 'mon',
                    hour=9, 
                    minute=0
                ),
                kwargs={"bot": bot, "chat_id": user_id, "category_id": user_info['category_id']},
                id=f"user_{user_id}_post" 
            )


def get_settings_text(user_id: int) -> str:
    data = get_user_data(user_id)
    return (f'<b>НАСТРОЙКИ:</b>\n'
            f'Частота отправки: {data["frequency"]}\n'
            f'Страна: {data["country"]}')


@router.message(CommandStart())
async def cmd_start(message: Message):
    if not scheduler.running:
        scheduler.start()
    await message.answer(
        'Привет! Перед использованием рекомендую настроить бота под свой вкус, '
        'выбрав внизу кнопку "Настройки"',
        reply_markup=kb.main
    )


@router.message(F.text == 'Настройки')
async def settings_handler(message: Message):
    await message.answer(
        get_settings_text(message.from_user.id),
        reply_markup=kb.settings,
        parse_mode='HTML'
    )


@router.callback_query(F.data == 'frequency')
async def frequency_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        'Как часто вы хотите получать новости?',
        reply_markup=kb.frequency_settings
    )


@router.callback_query(F.data == 'country')
async def country_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        'Выберите страну, новости которой вам интересны',
        reply_markup=await kb.categories()
    )


@router.callback_query(F.data.in_(("every-day", "once-week", "back")))
async def frequency_buttons_handler(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    data = callback.data
    user_info = get_user_data(user_id)

    if data == "every-day":
        user_info.update({
            "frequency": "Ежедневно",
            "day": None
        })
    elif data == "once-week":
        user_info.update({
            "frequency": "Еженедельно",
            "day": 'mon'
        })

    await update_scheduler(bot, user_id)
    await callback.answer()
    await callback.message.edit_text(
        get_settings_text(user_id),
        reply_markup=kb.settings,
        parse_mode='HTML'
    )


@router.callback_query(F.data.startswith("category_"))
async def category_buttons_handler(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    data = callback.data
    user_info = get_user_data(user_id)

    country_map = {
        "category_1": ("Китай", 1),
        "category_2": ("Япония", 2),
        "category_3": ("Корея", 3)
    }

    if data in country_map:
        country, category_id = country_map[data]
        user_info.update({
            "country": country,
            "category_id": category_id
        })

    await update_scheduler(bot, user_id)
    await callback.answer()
    await callback.message.edit_text(
        get_settings_text(user_id),
        reply_markup=kb.settings,
        parse_mode='HTML'
    )
from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton,
                           InlineKeyboardMarkup, InlineKeyboardButton)

from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database.requests import get_categories

main = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Настройки')]
    ],
    resize_keyboard=True,
    input_field_placeholder='Выберите пункт меню...'
)

settings = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Частота', callback_data='frequency'),
            InlineKeyboardButton(text='Страна', callback_data='country')
        ]
    ]
)

frequency_settings = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Ежедневно', callback_data='every-day'), 
            InlineKeyboardButton(text='Еженедельно', callback_data='once-week')
        ],
        [InlineKeyboardButton(text='Назад', callback_data='back')]
    ],
)

async def categories():
    all_categories = await get_categories()
    
    keyboard = InlineKeyboardBuilder()
    for category in all_categories:
        keyboard.add(InlineKeyboardButton(text=category.name, callback_data=f"category_{category.id}"))
    keyboard.add(InlineKeyboardButton(text='Назад', callback_data='back'))
    return keyboard.adjust(3).as_markup()
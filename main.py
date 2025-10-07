import asyncio

from aiogram import Bot, Dispatcher

from config import TOKEN
from app.handlers import router
from app.database.models import async_main
from app.get_posts import get_posts
    
async def run_bot():
    bot = Bot(TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)

async def main():
    await async_main()

    bot_task = asyncio.create_task(run_bot())
    posts_task = asyncio.create_task(get_posts())
    
    await asyncio.gather(bot_task, posts_task)
    
if __name__ == "__main__":
    try:
        print('Start')
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Exit')
    
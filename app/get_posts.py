import asyncio
from telethon import TelegramClient
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database.models import Category, Post, async_session
from config import API_ID, API_HASH


API_ID = API_ID
API_HASH = API_HASH
SESSION_NAME = 'tg_monitor_session'
CHANNELS = ['@novosti_korei', '@japanshortnews', '@chinesepanorama']
CHECK_INTERVAL = 60  

MIN_DATE = datetime(2025, 6, 13, tzinfo=timezone.utc)

CHANNEL_CATEGORIES = {
    '@chinesepanorama': 'Китай',
    '@japanshortnews': 'Япония',
    '@novosti_korei': 'Корея'
}

class TelegramMonitor:
    def __init__(self):
        self.client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
        self.last_post_ids = {}

    async def process_text(self, channel_username, text):
        if not text:
            return ""
            
        lines = text.split('\n')
        
        if channel_username == 'chinesepanorama':
            return '\n'.join(lines[:-1]) if len(lines) > 1 else text
        elif channel_username == 'novosti_korei':
            return '\n'.join(lines[:-7]) if len(lines) > 7 else text
        return text

    async def get_or_create_category(self, session: AsyncSession, name: str):
        result = await session.execute(
            select(Category).where(Category.name == name)
        )
        category = result.scalars().first()
        
        if not category:
            category = Category(name=name)
            session.add(category)
            await session.commit()
            await session.refresh(category)
        
        return category.id

    async def handle_new_post(self, channel_entity, message):
        if message.date < MIN_DATE:
            return

        if not message.text:
            return

        processed_text = await self.process_text(
            channel_entity.username, 
            message.text
        )

        category_name = CHANNEL_CATEGORIES.get(f"@{channel_entity.username}")
        if not category_name:
            print(f"Категория не найдена для канала @{channel_entity.username}")
            return

        async with async_session() as session:
            category_id = await self.get_or_create_category(session, category_name)
            
            existing_post = await session.execute(
                select(Post).where(
                    (Post.text == processed_text) &
                    (Post.date == message.date.isoformat())
                )
            )
            
            if not existing_post.scalars().first():
                post = Post(
                    text=processed_text,
                    date=message.date.isoformat(),
                    category=category_id
                )
                session.add(post)
                await session.commit()
                print(f"Добавлен пост от {message.date}: {processed_text[:50]}...")

    async def check_new_posts(self):
        for channel in CHANNELS:
            try:
                channel_entity = await self.client.get_entity(channel)
                
                async for message in self.client.iter_messages(
                    channel_entity,
                    offset_date=MIN_DATE,
                    reverse=True
                ):
                    await self.handle_new_post(channel_entity, message)
                    
            except Exception as e:
                print(f"Ошибка при проверке {channel}: {str(e)}")

    async def run(self):
        await self.client.start()
        print(f"Мониторинг каналов запущен (только посты после {MIN_DATE})...")
        
        while True:
            await self.check_new_posts()
            await asyncio.sleep(CHECK_INTERVAL)

async def get_posts():
    monitor = TelegramMonitor()
    try:
        await monitor.run()
    except KeyboardInterrupt:
        print("Мониторинг остановлен")
    finally:
        await monitor.client.disconnect()
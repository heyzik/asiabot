from app.database.models import async_session
from app.database.models import User, Category, Post
from sqlalchemy import select, update, delete
import datetime


async def set_user(tg_id: int) -> None:
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.tg_id == tg_id))
        
        if not user:
            session.add(User(tg_id=tg_id))
            await session.commit()
            
            
async def get_categories():
    async with async_session() as session:
        return await session.scalars(select(Category))
    

async def get_category_item(category_id, start_date: datetime, end_date: datetime):
    async with async_session() as session:
        return await session.scalars(select(Post).where(
                                        Post.category == category_id,
                                        Post.date >= start_date,
                                        Post.date <= end_date
                                    ))
    

async def set_post(text, date, category_id):
    async with async_session() as session:
        session.add(Post(text=text, date=date, category=category_id))
        await session.commit()
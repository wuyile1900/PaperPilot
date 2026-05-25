from app.db.database import SessionLocal
from sqlalchemy import select
from app.models.paper import Paper

db = SessionLocal()
result = db.execute(select(Paper).order_by(Paper.created_at.desc()))
papers = result.scalars().all()
print(f'Found {len(papers)} papers')
for p in papers:
    print(p.id, p.title)

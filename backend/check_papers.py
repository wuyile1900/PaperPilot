from app.db.database import SessionLocal
from sqlalchemy import select
from app.models.paper import Paper

db = SessionLocal()
result = db.execute(select(Paper).order_by(Paper.created_at.desc()))
papers = result.scalars().all()
print(f'Found {len(papers)} papers')
for p in papers:
    print(f'  ID: {p.id}')
    print(f'  Title: {p.title}')
    print(f'  Filename: {p.filename}')
    print(f'  Status: {p.parse_status}')
    print(f'  Error: {p.parse_error}')
    print(f'  File path: {p.file_path}')
    print('---')

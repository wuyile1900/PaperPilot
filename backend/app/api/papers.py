import os
import uuid
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.database import get_db
from app.models.paper import Paper
from app.models.user import User
from app.api.auth import get_current_user, get_current_user_optional
from app.config import get_settings
from app.services.pdf_parser import PDFParserService
from app.services.chunker import StructureAwareChunker

router = APIRouter()
settings = get_settings()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


@router.get("")
def list_papers(db: Session = Depends(get_db)):
    """List all papers."""
    result = db.execute(select(Paper).order_by(Paper.created_at.desc()))
    papers = result.scalars().all()
    return [
        {
            "id": str(p.id),
            "title": p.title,
            "authors": p.authors,
            "abstract": p.abstract,
            "filename": p.filename,
            "parse_status": p.parse_status,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in papers
    ]


@router.get("/{paper_id}")
def get_paper(paper_id: str, db: Session = Depends(get_db)):
    """Get paper details by ID."""
    result = db.execute(select(Paper).where(Paper.id == paper_id))
    paper = result.scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return {
        "id": str(paper.id),
        "title": paper.title,
        "authors": paper.authors,
        "abstract": paper.abstract,
        "keywords": paper.keywords,
        "section_tree": paper.section_tree,
        "parse_status": paper.parse_status,
        "created_at": paper.created_at.isoformat() if paper.created_at else None,
    }


@router.post("/upload")
def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Upload a PDF paper and trigger async parsing."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Save file
    file_id = str(uuid.uuid4())
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}_{file.filename}")

    content = file.file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File too large (max {settings.MAX_UPLOAD_SIZE_MB}MB)")

    with open(file_path, "wb") as f:
        f.write(content)

    # Create paper record
    paper = Paper(
        user_id=current_user.id if current_user else None,
        filename=file.filename,
        file_path=file_path,
        file_size=len(content),
        parse_status="pending",
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)

    # Trigger async parsing
    background_tasks.add_task(_parse_paper_task, str(paper.id), file_path)

    return {
        "id": str(paper.id),
        "filename": paper.filename,
        "parse_status": "pending",
        "message": "Upload successful, parsing in background",
    }


@router.delete("/{paper_id}")
def delete_paper(paper_id: str, db: Session = Depends(get_db)):
    """Delete a paper and its associated data."""
    result = db.execute(select(Paper).where(Paper.id == paper_id))
    paper = result.scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    # Delete file
    if os.path.exists(paper.file_path):
        os.remove(paper.file_path)

    db.delete(paper)
    db.commit()
    return {"message": "Paper deleted"}


def _parse_paper_task(paper_id: str, file_path: str):
    """Background task: parse PDF and generate chunks."""
    from app.db.database import SessionLocal
    from app.services.retriever import EmbeddingService

    db = SessionLocal()
    try:
        # Update status to parsing
        result = db.execute(select(Paper).where(Paper.id == paper_id))
        paper = result.scalar_one_or_none()
        if not paper:
            return

        paper.parse_status = "parsing"
        db.commit()

        # Step 1: Parse PDF
        parser = PDFParserService()
        parsed = parser.parse(file_path)

        paper.title = parsed.get("title")
        paper.authors = parsed.get("authors", [])
        paper.abstract = parsed.get("abstract")
        paper.section_tree = parsed.get("section_tree", {})
        db.commit()

        # Step 2: Structure-aware chunking
        chunker = StructureAwareChunker()
        chunks = chunker.chunk_paper(paper_id, parsed)

        # Step 3: Store chunks with embeddings
        embedder = EmbeddingService()
        embedder.store_chunks(db, paper_id, chunks)

        # Update status
        paper.parse_status = "completed"
        db.commit()

    except Exception as e:
        result = db.execute(select(Paper).where(Paper.id == paper_id))
        paper = result.scalar_one_or_none()
        if paper:
            paper.parse_status = "failed"
            paper.parse_error = str(e)
            db.commit()
    finally:
        db.close()

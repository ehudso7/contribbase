from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
import os

from .database import get_db, init_db, Contribution
from .schemas import ContributionCreate, ContributionResponse, UpvoteResponse

app = FastAPI(
    title="ContribBase",
    description="A community-powered knowledge base that gets better with free contributions. Every contribution increases value, performance, and the moat.",
    version="1.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ContribBase", "message": "Ready for contributions"}


@app.get("/api/contributions", response_model=List[ContributionResponse])
def list_contributions(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort: str = Query("upvotes", enum=["upvotes", "newest", "oldest"]),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Contribution)
    if category:
        query = query.filter(Contribution.category.ilike(f"%{category}%"))
    if search:
        query = query.filter(
            (Contribution.title.ilike(f"%{search}%")) | (Contribution.content.ilike(f"%{search}%"))
        )
    if sort == "upvotes":
        query = query.order_by(desc(Contribution.upvotes), desc(Contribution.created_at))
    elif sort == "newest":
        query = query.order_by(desc(Contribution.created_at))
    else:
        query = query.order_by(Contribution.created_at)
    return query.limit(limit).all()


@app.post("/api/contributions", response_model=ContributionResponse, status_code=201)
def create_contribution(payload: ContributionCreate, db: Session = Depends(get_db)):
    contribution = Contribution(
        title=payload.title.strip(),
        content=payload.content.strip(),
        category=payload.category.strip().lower(),
        contributor=payload.contributor.strip() if payload.contributor else "anonymous",
    )
    db.add(contribution)
    db.commit()
    db.refresh(contribution)
    return contribution


@app.get("/api/contributions/{contribution_id}", response_model=ContributionResponse)
def get_contribution(contribution_id: int, db: Session = Depends(get_db)):
    contribution = db.query(Contribution).filter(Contribution.id == contribution_id).first()
    if not contribution:
        raise HTTPException(status_code=404, detail="Contribution not found")
    return contribution


@app.post("/api/contributions/{contribution_id}/upvote", response_model=UpvoteResponse)
def upvote_contribution(contribution_id: int, db: Session = Depends(get_db)):
    contribution = db.query(Contribution).filter(Contribution.id == contribution_id).first()
    if not contribution:
        raise HTTPException(status_code=404, detail="Contribution not found")
    contribution.upvotes += 1
    db.commit()
    db.refresh(contribution)
    return UpvoteResponse(
        id=contribution.id,
        upvotes=contribution.upvotes,
        message="Upvoted! This contribution just became more valuable to the community.",
    )


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(Contribution).count()
    total_upvotes = db.query(func.sum(Contribution.upvotes)).scalar() or 0
    categories = db.query(Contribution.category).distinct().count()
    return {
        "total_contributions": total,
        "total_upvotes": total_upvotes,
        "unique_categories": categories,
        "moat_strength": total * 10 + total_upvotes,  # simple metric that grows with contributions
        "message": "Value and moat increase with every free contribution.",
    }


# Serve frontend
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/")
    def serve_frontend():
        return FileResponse(os.path.join(frontend_path, "index.html"))

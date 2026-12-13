from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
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
        "moat_strength": total * 10 + total_upvotes,
        "message": "Value and moat increase with every free contribution.",
    }


def _load_frontend_html() -> str:
    candidates = [
        os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html"),
        os.path.join(os.getcwd(), "frontend", "index.html"),
        "/var/task/frontend/index.html",
        os.path.join(os.path.dirname(__file__), "frontend", "index.html"),
    ]
    for path in candidates:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
    return """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>ContribBase</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font-family:system-ui;background:#0f1117;color:#e8eaed;padding:2rem;text-align:center}
h1{color:#4ade80}</style></head>
<body><h1>ContribBase</h1>
<p>Community knowledge that grows with free contributions.</p>
<p><a href="/api/stats" style="color:#4ade80">View API stats</a> · <a href="/health" style="color:#4ade80">Health</a></p>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    return _load_frontend_html()

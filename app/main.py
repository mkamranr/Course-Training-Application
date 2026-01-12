"""
Main FastAPI application for the Courses Training Platform.
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.database import async_engine, Base
from app.routers import courses, documents, quizzes


# Create media directory if it doesn't exist
os.makedirs("media/uploads", exist_ok=True)
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("templates", exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown."""
    # Startup: Create database tables
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created successfully")
    
    yield
    
    # Shutdown: Close database connections
    await async_engine.dispose()
    print("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Courses Training Platform API",
    description="AI-powered course management and quiz generation platform",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="templates")


# ==================== API Routers ====================

app.include_router(courses.router)
app.include_router(documents.router)
app.include_router(quizzes.router)


# ==================== API Info & Health ====================

@app.get("/api", tags=["API"])
async def api_info():
    """API information endpoint."""
    return {
        "name": "Courses Training Platform API",
        "version": "1.0.0",
        "description": "AI-powered course management and quiz generation platform",
        "endpoints": {
            "courses": "/api/courses",
            "documentation": "/docs"
        }
    }


@app.get("/api/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "courses-training-api"}


# ==================== Frontend Routes ====================

@app.get("/", response_class=HTMLResponse, tags=["Frontend"])
async def index():
    """Serve the main dashboard page."""
    return templates.TemplateResponse("dashboard.html", {"request": {}})


@app.get("/courses", response_class=HTMLResponse, tags=["Frontend"])
async def courses_page():
    """Serve the courses listing page."""
    return templates.TemplateResponse("courses.html", {"request": {}})


@app.get("/courses/{course_id}", response_class=HTMLResponse, tags=["Frontend"])
async def course_detail_page(course_id: int):
    """Serve the course detail page."""
    return templates.TemplateResponse("course_detail.html", {"request": {}, "course_id": course_id})


@app.get("/courses/{course_id}/quizzes/{quiz_id}", response_class=HTMLResponse, tags=["Frontend"])
async def take_quiz_page(course_id: int, quiz_id: int):
    """Serve the quiz taking page."""
    return templates.TemplateResponse(
        "take_quiz.html", 
        {"request": {}, "course_id": course_id, "quiz_id": quiz_id}
    )


@app.get("/quiz/{attempt_id}/results", response_class=HTMLResponse, tags=["Frontend"])
async def quiz_results_page(attempt_id: int):
    """Serve the quiz results page."""
    return templates.TemplateResponse(
        "quiz_results.html", 
        {"request": {}, "attempt_id": attempt_id}
    )


# ==================== Run with uvicorn ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

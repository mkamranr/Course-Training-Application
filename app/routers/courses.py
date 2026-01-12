"""
Course management API endpoints.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.crud import (
    get_courses, get_course_by_id, create_course, 
    update_course, delete_course, get_course_statistics
)
from app.schemas import (
    CourseCreate, CourseUpdate, CourseResponse, CourseDetailResponse,
    CourseStatistics, ErrorResponse
)


router = APIRouter(prefix="/api/courses", tags=["Courses"])


@router.get("", response_model=List[CourseResponse])
async def list_courses(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all courses with pagination."""
    courses = await get_courses(db, skip=skip, limit=limit)
    return courses


@router.get("/summary", response_model=List[CourseStatistics])
async def list_courses_with_statistics(
    db: AsyncSession = Depends(get_db)
):
    """List all courses with their statistics."""
    from app.crud import get_all_courses_summary
    return await get_all_courses_summary(db)


@router.get("/{course_id}", response_model=CourseDetailResponse)
async def get_course(
    course_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get course details including documents and quizzes."""
    course = await get_course_by_id(db, course_id)
    
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return course


@router.post("", response_model=CourseResponse, status_code=201)
async def create_new_course(
    course: CourseCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new course."""
    return await create_course(db, course)


@router.patch("/{course_id}", response_model=CourseResponse)
async def update_existing_course(
    course_id: int,
    course_update: CourseUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an existing course."""
    course = await update_course(db, course_id, course_update)
    
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return course


@router.delete("/{course_id}", status_code=204)
async def delete_existing_course(
    course_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a course and all related content."""
    success = await delete_course(db, course_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return None


@router.get("/{course_id}/statistics", response_model=CourseStatistics)
async def get_course_stats(
    course_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get statistics for a specific course."""
    stats = await get_course_statistics(db, course_id)
    
    if not stats:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return stats

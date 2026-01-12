"""
Quiz management and quiz-taking API endpoints.
"""
import json
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.crud import (
    get_quizzes_by_course, get_quiz_by_id, get_quiz_for_taker,
    create_quiz, delete_quiz, create_quiz_attempt, submit_quiz_attempt,
    get_attempt_by_id, get_documents_by_course, create_questions_batch
)
from app.schemas import (
    QuizGenerateRequest, QuizResponse, QuizDetailResponse,
    QuizDetailForTaker, QuizSubmitRequest, QuizResultResponse,
    QuestionResult, ErrorResponse
)
from app.services.document_parser import DocumentParser
from app.services.llm_service import get_llm_service, LLMGenerationError


router = APIRouter(prefix="/api/courses/{course_id}/quizzes", tags=["Quizzes"])


@router.get("", response_model=List[QuizResponse])
async def list_course_quizzes(
    course_id: int,
    db: AsyncSession = Depends(get_db)
):
    """List all quizzes for a course."""
    quizzes = await get_quizzes_by_course(db, course_id)
    return quizzes


@router.post("/generate", response_model=QuizResponse, status_code=201)
async def generate_quiz(
    course_id: int,
    request: QuizGenerateRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate a quiz from course documents using vLLM.
    
    This endpoint:
    1. Fetches all documents and their extracted text
    2. Sends text to vLLM for quiz generation
    3. Creates quiz and questions in database
    """
    # Step 1: Get all documents with extracted text
    documents = await get_documents_by_course(db, course_id)
    
    # Filter documents that have extracted text
    docs_with_text = [
        doc for doc in documents 
        if doc.extracted_text and len(doc.extracted_text) > 100
    ]
    
    if not docs_with_text:
        raise HTTPException(
            status_code=400,
            detail="No documents with extracted text found. "
                   "Please upload and process documents before generating a quiz."
        )
    
    # Combine all text content
    combined_text = ""
    for doc in docs_with_text:
        combined_text += f"\n\n=== Document: {doc.filename} ===\n\n"
        combined_text += doc.extracted_text
    
    # Truncate if too long for context window
    max_chars = int(os.getenv("MAX_CONTEXT_CHARS", "15000"))
    combined_text = DocumentParser.truncate_for_context(combined_text, max_chars)
    
    # Step 2: Generate quiz using LLM
    llm_service = get_llm_service()
    
    try:
        quiz_generation = await llm_service.generate_quiz(
            document_text=combined_text,
            num_questions=request.num_questions,
            difficulty=request.difficulty
        )
    except LLMGenerationError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Failed to generate quiz from LLM: {str(e)}"
        )
    
    if not quiz_generation.questions:
        raise HTTPException(
            status_code=500,
            detail="LLM failed to generate any valid questions from the documents"
        )
    
    # Step 3: Create quiz record
    quiz = await create_quiz(
        db=db,
        course_id=course_id,
        title=request.title,
        description=request.description,
        difficulty=request.difficulty,
        num_questions=len(quiz_generation.questions)
    )
    
    # Step 4: Create questions in batch
    questions_data = []
    for i, q in enumerate(quiz_generation.questions):
        questions_data.append({
            "quiz_id": quiz.id,
            "question_text": q.question,
            "options": q.options,
            "correct_answer": q.correct_answer,
            "explanation": q.explanation
        })
    
    await create_questions_batch(db, questions_data)
    
    return quiz


@router.get("/{quiz_id}", response_model=QuizDetailResponse)
async def get_quiz_details(
    course_id: int,
    quiz_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get quiz details including all questions (for admin review)."""
    quiz = await get_quiz_by_id(db, quiz_id)
    
    if not quiz or quiz.course_id != course_id:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    return quiz


@router.get("/{quiz_id}/take", response_model=QuizDetailForTaker)
async def get_quiz_for_taking(
    course_id: int,
    quiz_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get quiz details for taking (without correct answers)."""
    quiz = await get_quiz_for_taker(db, quiz_id)
    
    if not quiz or quiz.course_id != course_id:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    # Convert to response schema without correct answers
    questions = []
    for q in quiz.questions:
        questions.append({
            "id": q.id,
            "question_text": q.question_text,
            "options": json.loads(q.options) if isinstance(q.options, str) else q.options,
            "question_number": q.question_number
        })
    
    return {
        "id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "difficulty": quiz.difficulty,
        "num_questions": quiz.num_questions,
        "questions": questions,
        "course_id": quiz.course_id,
        "course_title": quiz.course.title if quiz.course else ""
    }


@router.post("/{quiz_id}/start", response_model=dict)
async def start_quiz_attempt(
    course_id: int,
    quiz_id: int,
    user_identifier: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Start a quiz attempt and return the attempt ID."""
    quiz = await get_quiz_for_taker(db, quiz_id)
    
    if not quiz or quiz.course_id != course_id:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    attempt = await create_quiz_attempt(
        db=db,
        quiz_id=quiz_id,
        user_identifier=user_identifier
    )
    
    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz_id,
        "title": quiz.title,
        "num_questions": quiz.num_questions,
        "started_at": attempt.started_at.isoformat()
    }


@router.post("/{quiz_id}/submit", response_model=QuizResultResponse)
async def submit_quiz(
    course_id: int,
    quiz_id: int,
    request: QuizSubmitRequest,
    user_identifier: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Submit quiz answers and get results."""
    # Get quiz with questions
    quiz = await get_quiz_by_id(db, quiz_id)
    
    if not quiz or quiz.course_id != course_id:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    if not quiz.questions:
        raise HTTPException(status_code=400, detail="Quiz has no questions")
    
    # Create answer lookup
    answers_map = {q.id: q for q in quiz.questions}
    total_questions = len(quiz.questions)
    correct_count = 0
    results = []
    
    # Grade each answer
    for submission in request.answers:
        question = answers_map.get(submission.question_id)
        
        if not question:
            results.append({
                "question_id": submission.question_id,
                "question_text": "Unknown question",
                "user_answer": submission.selected_answer,
                "correct_answer": "",
                "is_correct": False,
                "explanation": None
            })
            continue
        
        question_options = json.loads(question.options) if isinstance(question.options, str) else question.options
        is_correct = submission.selected_answer.strip().lower() == question.correct_answer.strip().lower()
        
        if is_correct:
            correct_count += 1
        
        results.append({
            "question_id": question.id,
            "question_text": question.question_text,
            "user_answer": submission.selected_answer,
            "correct_answer": question.correct_answer,
            "is_correct": is_correct,
            "explanation": question.explanation
        })
    
    # Calculate score
    score = (correct_count / total_questions * 100) if total_questions > 0 else 0
    passed = score >= 70  # 70% passing threshold
    
    # Create attempt record
    attempt = await create_quiz_attempt(
        db=db,
        quiz_id=quiz_id,
        user_identifier=user_identifier,
        answers={"answers": [{"q_id": a.question_id, "a": a.selected_answer} for a in request.answers]}
    )
    
    # Update attempt with results
    await submit_quiz_attempt(
        db=db,
        attempt_id=attempt.id,
        score=score,
        correct_answers=correct_count,
        total_questions=total_questions
    )
    
    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz_id,
        "quiz_title": quiz.title,
        "score": round(score, 2),
        "total_questions": total_questions,
        "correct_answers": correct_count,
        "percentage": round(score, 2),
        "passed": passed,
        "difficulty": quiz.difficulty,
        "results": results
    }


@router.delete("/{quiz_id}", status_code=204)
async def delete_quiz(
    course_id: int,
    quiz_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a quiz and all its questions."""
    # Verify quiz belongs to course
    quiz = await get_quiz_by_id(db, quiz_id)
    
    if not quiz or quiz.course_id != course_id:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    success = await delete_quiz(db, quiz_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete quiz")
    
    return None


# Import os for environment variable access
import os

"""
Database CRUD operations for the courses training application.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from sqlalchemy.orm import selectinload
from datetime import datetime

from app.models import Course, Document, Quiz, Question, QuizAttempt, DifficultyLevel
from app.schemas import CourseCreate, CourseUpdate, QuizCreate, GenerationStatus


# ==================== Course CRUD ====================

async def get_courses(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[Course]:
    """Get all courses with pagination."""
    result = await db.execute(
        select(Course)
        .order_by(Course.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


async def get_course_by_id(db: AsyncSession, course_id: int) -> Optional[Course]:
    """Get a course by ID with all relationships loaded."""
    result = await db.execute(
        select(Course)
        .where(Course.id == course_id)
        .options(
            selectinload(Course.documents),
            selectinload(Course.quizzes).selectinload(Quiz.questions)
        )
    )
    return result.scalar_one_or_none()


async def create_course(db: AsyncSession, course: CourseCreate) -> Course:
    """Create a new course."""
    db_course = Course(
        title=course.title,
        description=course.description
    )
    db.add(db_course)
    await db.commit()
    await db.refresh(db_course)
    return db_course


async def update_course(db: AsyncSession, course_id: int, course_update: CourseUpdate) -> Optional[Course]:
    """Update an existing course."""
    result = await db.execute(
        select(Course).where(Course.id == course_id)
    )
    db_course = result.scalar_one_or_none()
    
    if not db_course:
        return None
    
    update_data = course_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_course, field, value)
    
    db_course.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(db_course)
    return db_course


async def delete_course(db: AsyncSession, course_id: int) -> bool:
    """Delete a course and all related documents, quizzes, and questions."""
    result = await db.execute(
        select(Course).where(Course.id == course_id)
    )
    db_course = result.scalar_one_or_none()
    
    if not db_course:
        return False
    
    await db.delete(db_course)
    await db.commit()
    return True


# ==================== Document CRUD ====================

async def get_documents_by_course(db: AsyncSession, course_id: int) -> List[Document]:
    """Get all documents for a course."""
    result = await db.execute(
        select(Document)
        .where(Document.course_id == course_id)
        .order_by(Document.created_at.desc())
    )
    return result.scalars().all()


async def get_document_by_id(db: AsyncSession, document_id: int) -> Optional[Document]:
    """Get a document by ID."""
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    return result.scalar_one_or_none()


async def create_document(
    db: AsyncSession,
    course_id: int,
    filename: str,
    file_path: str,
    file_type: str,
    file_size: Optional[int] = None,
    extracted_text: Optional[str] = None
) -> Document:
    """Create a new document record."""
    db_document = Document(
        course_id=course_id,
        filename=filename,
        file_path=file_path,
        file_type=file_type,
        file_size=file_size,
        extracted_text=extracted_text
    )
    db.add(db_document)
    await db.commit()
    await db.refresh(db_document)
    return db_document


async def update_document_text(db: AsyncSession, document_id: int, extracted_text: str) -> Optional[Document]:
    """Update document with extracted text."""
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    db_document = result.scalar_one_or_none()
    
    if not db_document:
        return None
    
    db_document.extracted_text = extracted_text
    await db.commit()
    await db.refresh(db_document)
    return db_document


async def delete_document(db: AsyncSession, document_id: int) -> bool:
    """Delete a document record."""
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    db_document = result.scalar_one_or_none()
    
    if not db_document:
        return False
    
    await db.delete(db_document)
    await db.commit()
    return True


# ==================== Quiz CRUD ====================

async def get_quizzes_by_course(db: AsyncSession, course_id: int) -> List[Quiz]:
    """Get all quizzes for a course."""
    result = await db.execute(
        select(Quiz)
        .where(Quiz.course_id == course_id)
        .order_by(Quiz.created_at.desc())
    )
    return result.scalars().all()


async def get_quiz_by_id(db: AsyncSession, quiz_id: int) -> Optional[Quiz]:
    """Get a quiz by ID with all questions loaded."""
    result = await db.execute(
        select(Quiz)
        .where(Quiz.id == quiz_id)
        .options(
            selectinload(Quiz.questions),
            selectinload(Quiz.course)
        )
    )
    return result.scalar_one_or_none()


async def get_quiz_for_taker(db: AsyncSession, quiz_id: int) -> Optional[Quiz]:
    """Get quiz for taking (without correct answers)."""
    result = await db.execute(
        select(Quiz)
        .where(Quiz.id == quiz_id)
        .options(
            selectinload(Quiz.questions),
            selectinload(Quiz.course)
        )
    )
    return result.scalar_one_or_none()


async def create_quiz(db: AsyncSession, quiz: QuizCreate) -> Quiz:
    """Create a new quiz."""
    db_quiz = Quiz(
        course_id=quiz.course_id,
        title=quiz.title,
        description=quiz.description,
        difficulty=quiz.difficulty,
        num_questions=quiz.num_questions
    )
    db.add(db_quiz)
    await db.commit()
    await db.refresh(db_quiz)
    return db_quiz


async def delete_quiz(db: AsyncSession, quiz_id: int) -> bool:
    """Delete a quiz and all related questions and attempts."""
    result = await db.execute(
        select(Quiz).where(Quiz.id == quiz_id)
    )
    db_quiz = result.scalar_one_or_none()
    
    if not db_quiz:
        return False
    
    await db.delete(db_quiz)
    await db.commit()
    return True


# ==================== Question CRUD ====================

async def create_question(
    db: AsyncSession,
    quiz_id: int,
    question_text: str,
    options: List[str],
    correct_answer: str,
    explanation: Optional[str] = None,
    question_number: int = 0
) -> Question:
    """Create a new question."""
    db_question = Question(
        quiz_id=quiz_id,
        question_text=question_text,
        options=json.dumps(options),
        correct_answer=correct_answer,
        explanation=explanation,
        question_number=question_number
    )
    db.add(db_question)
    await db.commit()
    await db.refresh(db_question)
    return db_question


async def create_questions_batch(db: AsyncSession, questions_data: List[dict]) -> List[Question]:
    """Create multiple questions in batch."""
    questions = []
    for i, q_data in enumerate(questions_data):
        question = Question(
            quiz_id=q_data["quiz_id"],
            question_text=q_data["question_text"],
            options=json.dumps(q_data["options"]),
            correct_answer=q_data["correct_answer"],
            explanation=q_data.get("explanation"),
            question_number=i + 1
        )
        db.add(question)
        questions.append(question)
    
    await db.commit()
    for question in questions:
        await db.refresh(question)
    
    return questions


async def get_questions_by_quiz(db: AsyncSession, quiz_id: int) -> List[Question]:
    """Get all questions for a quiz."""
    result = await db.execute(
        select(Question)
        .where(Question.quiz_id == quiz_id)
        .order_by(Question.question_number)
    )
    return result.scalars().all()


# ==================== Quiz Attempt CRUD ====================

async def create_quiz_attempt(
    db: AsyncSession,
    quiz_id: int,
    user_identifier: Optional[str] = None,
    answers: Optional[dict] = None
) -> QuizAttempt:
    """Create a new quiz attempt."""
    db_attempt = QuizAttempt(
        quiz_id=quiz_id,
        user_identifier=user_identifier,
        answers=json.dumps(answers) if answers else None
    )
    db.add(db_attempt)
    await db.commit()
    await db.refresh(db_attempt)
    return db_attempt


async def submit_quiz_attempt(
    db: AsyncSession,
    attempt_id: int,
    score: float,
    correct_answers: int,
    total_questions: int
) -> Optional[QuizAttempt]:
    """Update quiz attempt with results."""
    result = await db.execute(
        select(QuizAttempt).where(QuizAttempt.id == attempt_id)
    )
    db_attempt = result.scalar_one_or_none()
    
    if not db_attempt:
        return None
    
    db_attempt.score = score
    db_attempt.correct_answers = correct_answers
    db_attempt.total_questions = total_questions
    db_attempt.completed_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(db_attempt)
    return db_attempt


async def get_attempt_by_id(db: AsyncSession, attempt_id: int) -> Optional[QuizAttempt]:
    """Get a quiz attempt by ID."""
    result = await db.execute(
        select(QuizAttempt)
        .where(QuizAttempt.id == attempt_id)
        .options(selectinload(QuizAttempt.quiz).selectinload(Quiz.questions))
    )
    return result.scalar_one_or_none()


async def get_attempts_by_quiz(db: AsyncSession, quiz_id: int) -> List[QuizAttempt]:
    """Get all attempts for a quiz."""
    result = await db.execute(
        select(QuizAttempt)
        .where(QuizAttempt.quiz_id == quiz_id)
        .order_by(QuizAttempt.completed_at.desc())
    )
    return result.scalars().all()


# ==================== Statistics & Helper Functions ====================

async def get_course_statistics(db: AsyncSession, course_id: int) -> Optional[dict]:
    """Get statistics for a course."""
    # Get course
    course_result = await db.execute(
        select(Course).where(Course.id == course_id)
    )
    course = course_result.scalar_one_or_none()
    
    if not course:
        return None
    
    # Count documents
    doc_count = await db.execute(
        select(func.count(Document.id)).where(Document.course_id == course_id)
    )
    total_documents = doc_count.scalar() or 0
    
    # Count quizzes
    quiz_count = await db.execute(
        select(func.count(Quiz.id)).where(Quiz.course_id == course_id)
    )
    total_quizzes = quiz_count.scalar() or 0
    
    # Count attempts and calculate average score
    attempt_query = await db.execute(
        select(
            func.count(QuizAttempt.id).label('total_attempts'),
            func.avg(QuizAttempt.score).label('avg_score')
        )
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .where(Quiz.course_id == course_id)
    )
    attempt_stats = attempt_query.first()
    total_attempts = attempt_stats.total_attempts or 0
    average_score = float(attempt_stats.avg_score) if attempt_stats.avg_score else None
    
    return {
        "course_id": course_id,
        "course_title": course.title,
        "total_documents": total_documents,
        "total_quizzes": total_quizzes,
        "total_attempts": total_attempts,
        "average_score": round(average_score, 2) if average_score else None
    }


async def get_all_courses_summary(db: AsyncSession) -> List[dict]:
    """Get summary of all courses with statistics."""
    courses_result = await db.execute(select(Course))
    courses = courses_result.scalars().all()
    
    summaries = []
    for course in courses:
        stats = await get_course_statistics(db, course.id)
        if stats:
            summaries.append(stats)
    
    return summaries


# Import json for options serialization
import json

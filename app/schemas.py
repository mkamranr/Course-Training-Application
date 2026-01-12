"""
Pydantic schemas for API request/response validation.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
import json


# ==================== Course Schemas ====================

class CourseBase(BaseModel):
    """Base course schema with common fields."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class CourseCreate(CourseBase):
    """Schema for creating a new course."""
    pass


class CourseUpdate(BaseModel):
    """Schema for updating a course."""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None


class CourseResponse(CourseBase):
    """Schema for course response."""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CourseDetailResponse(CourseResponse):
    """Schema for detailed course response with documents and quizzes."""
    documents: List["DocumentResponse"] = []
    quizzes: List["QuizResponse"] = []
    
    class Config:
        from_attributes = True


# ==================== Document Schemas ====================

class DocumentBase(BaseModel):
    """Base document schema."""
    filename: str
    file_type: str
    file_size: Optional[int] = None


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    id: int
    course_id: int
    file_path: str
    created_at: datetime
    has_extracted_text: bool  # Indicates if text has been extracted
    
    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    """Response after document upload."""
    message: str
    document: DocumentResponse


# ==================== Quiz Schemas ====================

class QuizBase(BaseModel):
    """Base quiz schema."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    num_questions: int = Field(default=10, ge=1, le=50)


class QuizCreate(QuizBase):
    """Schema for creating a new quiz."""
    course_id: int


class QuizGenerateRequest(BaseModel):
    """Request schema for generating a quiz from documents."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    num_questions: int = Field(default=10, ge=1, le=50)


class QuizResponse(QuizBase):
    """Schema for quiz response."""
    id: int
    course_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class QuizDetailResponse(QuizResponse):
    """Schema for detailed quiz response with questions."""
    questions: List["QuestionResponse"] = []
    
    class Config:
        from_attributes = True


class QuizListResponse(BaseModel):
    """Schema for list of quizzes response."""
    quiz_id: int
    title: str
    description: Optional[str]
    difficulty: str
    num_questions: int
    created_at: datetime
    course_id: int
    course_title: str
    
    class Config:
        from_attributes = True


# ==================== Question Schemas ====================

class QuestionBase(BaseModel):
    """Base question schema."""
    question_text: str
    options: List[str]
    correct_answer: str
    explanation: Optional[str] = None
    question_number: int = 0


class QuestionResponse(QuestionBase):
    """Schema for question response (without correct answer for quiz taking)."""
    id: int
    quiz_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class QuestionForQuizTaker(BaseModel):
    """Schema for question when taking quiz (no correct answer)."""
    id: int
    question_text: str
    options: List[str]
    question_number: int
    
    class Config:
        from_attributes = True


class QuizDetailForTaker(BaseModel):
    """Schema for quiz details when taking quiz."""
    id: int
    title: str
    description: Optional[str]
    difficulty: str
    num_questions: int
    questions: List[QuestionForQuizTaker]
    course_id: int
    course_title: str
    
    class Config:
        from_attributes = True


# ==================== Quiz Attempt Schemas ====================

class AnswerSubmission(BaseModel):
    """Schema for a single answer submission."""
    question_id: int
    selected_answer: str


class QuizSubmitRequest(BaseModel):
    """Request schema for submitting quiz answers."""
    answers: List[AnswerSubmission]


class QuizAttemptResponse(BaseModel):
    """Schema for quiz attempt response."""
    id: int
    quiz_id: int
    user_identifier: Optional[str]
    score: float
    total_questions: int
    correct_answers: int
    started_at: datetime
    completed_at: datetime
    
    class Config:
        from_attributes = True


class QuizResultResponse(BaseModel):
    """Schema for detailed quiz results."""
    attempt_id: int
    quiz_id: int
    quiz_title: str
    score: float
    total_questions: int
    correct_answers: int
    percentage: float
    passed: bool
    difficulty: str
    results: List["QuestionResult"]


class QuestionResult(BaseModel):
    """Schema for individual question result."""
    question_id: int
    question_text: str
    user_answer: str
    correct_answer: str
    is_correct: bool
    explanation: Optional[str] = None
    
    class Config:
        from_attributes = True


# ==================== Generation Status Schemas ====================

class GenerationStatus(BaseModel):
    """Schema for quiz generation status."""
    status: str  # pending, processing, completed, failed
    message: str
    quiz_id: Optional[int] = None


class ErrorResponse(BaseModel):
    """Schema for error responses."""
    detail: str
    error_code: Optional[str] = None


# ==================== Statistics Schemas ====================

class CourseStatistics(BaseModel):
    """Schema for course statistics."""
    course_id: int
    course_title: str
    total_documents: int
    total_quizzes: int
    total_attempts: int
    average_score: Optional[float] = None


# Update forward references
CourseDetailResponse.model_rebuild()
QuizDetailResponse.model_rebuild()
QuizResultResponse.model_rebuild()

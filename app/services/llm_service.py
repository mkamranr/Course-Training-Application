"""
LLM service for generating quiz questions using vLLM.
"""
import os
import json
import asyncio
from typing import List, Dict, Optional, Any
from openai import AsyncOpenAI
from pydantic import BaseModel


class QuizQuestion(BaseModel):
    """Schema for a generated quiz question."""
    question: str
    options: List[str]
    correct_answer: str
    explanation: Optional[str] = None


class QuizGenerationResponse(BaseModel):
    """Schema for the quiz generation response."""
    questions: List[QuizQuestion]
    total_generated: int
    generation_notes: Optional[str] = None


class LLMService:
    """Service for generating quiz questions using vLLM."""
    
    def __init__(self):
        """Initialize the LLM service with vLLM configuration."""
        self.base_url = os.getenv(
            "VLLM_BASE_URL", 
            "http://localhost:8000/v1"
        )
        self.model = os.getenv(
            "VLLM_MODEL", 
            "meta-llama/Llama-2-7b-chat-hf"
        )
        self.temperature = float(os.getenv("VLLM_TEMPERATURE", "0.7"))
        self.max_tokens = int(os.getenv("VLLM_MAX_TOKENS", "4096"))
        
        # Create async client for vLLM
        self.client = AsyncOpenAI(
            api_key="not-needed",  # vLLM doesn't require API keys
            base_url=self.base_url,
        )
    
    async def generate_quiz(
        self,
        document_text: str,
        num_questions: int = 10,
        difficulty: str = "medium"
    ) -> QuizGenerationResponse:
        """
        Generate quiz questions from document text.
        
        Args:
            document_text: The extracted text from course documents
            num_questions: Number of questions to generate
            difficulty: Difficulty level (easy, medium, hard)
        
        Returns:
            QuizGenerationResponse with generated questions
        """
        # Create the prompt for quiz generation
        prompt = self._create_quiz_prompt(document_text, num_questions, difficulty)
        
        try:
            # Call vLLM API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt(difficulty)
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=False
            )
            
            # Parse the response
            content = response.choices[0].message.content
            return self._parse_llm_response(content, num_questions)
            
        except Exception as e:
            raise LLMGenerationError(f"Failed to generate quiz: {str(e)}")
    
    def _get_system_prompt(self, difficulty: str) -> str:
        """
        Get the system prompt based on difficulty level.
        
        Args:
            difficulty: The difficulty level for the quiz
        
        Returns:
            System prompt string
        """
        difficulty_prompts = {
            "easy": """You are an expert educational content creator specializing in creating beginner-friendly quizzes. 
Your questions should focus on basic concepts, definitions, and fundamental understanding. 
Use straightforward language and ensure most students can answer correctly if they've read the material.""",
            
            "medium": """You are an expert educational content creator specializing in creating well-balanced quizzes. 
Your questions should test understanding of key concepts, relationships between ideas, and application of knowledge. 
Balance between recall and application questions.""",
            
            "hard": """You are an expert educational content creator specializing in creating challenging quizzes. 
Your questions should test deep understanding, critical thinking, analysis of complex scenarios, and the ability 
to apply knowledge to novel situations. Include questions that require synthesis and evaluation."""
        }
        
        base_prompt = difficulty_prompts.get(
            difficulty, 
            difficulty_prompts["medium"]
        )
        
        return base_prompt + """
        
Important guidelines:
1. Generate questions ONLY based on the provided text content
2. Do not make up information not present in the source material
3. If the text doesn't contain enough information for a question, skip it
4. Always provide 4 options (A, B, C, D) for each question
5. Ensure the correct answer is clearly identifiable
6. Provide a brief explanation for each answer
"""
    
    def _create_quiz_prompt(
        self, 
        document_text: str, 
        num_questions: int,
        difficulty: str
    ) -> str:
        """
        Create the user prompt for quiz generation.
        
        Args:
            document_text: The source document text
            num_questions: Number of questions to generate
            difficulty: Difficulty level
        
        Returns:
            Complete prompt string
        """
        return f"""Based on the following course material, generate {num_questions} {difficulty}-level multiple choice questions.

Each question should have:
- A clear, concise question stem
- 4 answer options (A, B, C, D)
- One clearly correct answer
- A brief explanation of why the answer is correct

Course Material:
---
{document_text}
---

Respond with a valid JSON object in this format:
{{
    "questions": [
        {{
            "question": "Question text here?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct_answer": "Option A",
            "explanation": "Brief explanation why this is correct"
        }}
    ],
    "generation_notes": "Any notes about the generation process"
}}

Ensure the JSON is valid and can be parsed programmatically. Only include questions that can be answered from the provided material."""
    
    def _parse_llm_response(
        self, 
        content: str, 
        expected_count: int
    ) -> QuizGenerationResponse:
        """
        Parse the LLM response and extract quiz questions.
        
        Args:
            content: Raw response content from LLM
            expected_count: Number of questions expected
        
        Returns:
            QuizGenerationResponse with parsed questions
        """
        try:
            # Try to extract JSON from the response
            # Sometimes the model wraps JSON in markdown code blocks
            clean_content = content.strip()
            
            # Remove markdown code block markers if present
            if clean_content.startswith("```json"):
                clean_content = clean_content[7:]
            elif clean_content.startswith("```"):
                clean_content = clean_content[3:]
            
            if clean_content.endswith("```"):
                clean_content = clean_content[:-3]
            
            # Parse JSON
            data = json.loads(clean_content.strip())
            
            # Validate and create questions
            questions = []
            for q_data in data.get("questions", []):
                question = QuizQuestion(
                    question=q_data.get("question", ""),
                    options=q_data.get("options", []),
                    correct_answer=q_data.get("correct_answer", ""),
                    explanation=q_data.get("explanation")
                )
                if question.question and question.options and question.correct_answer:
                    questions.append(question)
            
            return QuizGenerationResponse(
                questions=questions,
                total_generated=len(questions),
                generation_notes=data.get("generation_notes")
            )
            
        except json.JSONDecodeError as e:
            # If JSON parsing fails, try to extract questions manually
            raise LLMGenerationError(
                f"Failed to parse LLM response as JSON: {str(e)}. "
                f"Response was: {content[:500]}..."
            )
    
    async def test_connection(self) -> Dict[str, Any]:
        """
        Test connection to vLLM server.
        
        Returns:
            Dictionary with connection status and model info
        """
        try:
            # Make a simple test request
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": "Say 'Hello' if you can hear me."}
                ],
                max_tokens=10
            )
            
            return {
                "status": "connected",
                "model": self.model,
                "base_url": self.base_url,
                "response": response.choices[0].message.content
            }
            
        except Exception as e:
            return {
                "status": "error",
                "model": self.model,
                "base_url": self.base_url,
                "error": str(e)
            }


class LLMGenerationError(Exception):
    """Custom exception for LLM generation errors."""
    pass


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create the LLM service singleton."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service

# Courses Training Platform

A comprehensive, AI-powered courses training application built with Python (FastAPI) and HTML/jQuery. This platform allows administrators to upload course materials and automatically generate multiple-choice quizzes using vLLM (Large Language Model).

## 🌟 Features

### Course Management
- Create, view, update, and delete courses
- Add detailed descriptions and organize training materials
- Track course statistics (documents, quizzes, attempts)

### Document Management
- Upload documents in multiple formats:
  - PDF (.pdf)
  - Word Documents (.docx)
  - Text Files (.txt)
- Automatic text extraction and processing
- Support for processing multiple documents per course

### AI-Powered Quiz Generation
- Generate quizzes from course materials using vLLM
- Configurable quiz parameters:
  - Number of questions (1-50)
  - Difficulty levels (Easy, Medium, Hard)
- All questions are multiple-choice with 4 options
- Automatic answer key generation with explanations

### Quiz Taking
- Interactive quiz interface with progress tracking
- Question navigator for easy navigation
- Immediate results and score calculation
- Detailed results with explanations

## 🏗️ Architecture

```
courses_training_app/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── database.py             # Database configuration
│   ├── models.py               # SQLAlchemy database models
│   ├── schemas.py              # Pydantic request/response schemas
│   ├── crud.py                 # Database operations
│   ├── routers/                # API endpoints
│   │   ├── courses.py
│   │   ├── documents.py
│   │   └── quizzes.py
│   └── services/               # Business logic
│       ├── document_parser.py  # PDF/DOCX text extraction
│       └── llm_service.py      # vLLM integration
├── templates/                  # HTML templates (jQuery)
│   ├── base.html
│   ├── dashboard.html
│   ├── courses.html
│   ├── course_detail.html
│   ├── take_quiz.html
│   └── quiz_results.html
├── static/                     # Static assets
│   ├── css/styles.css
│   └── js/app.js
├── media/                      # Uploaded files storage
├── requirements.txt
├── .env.example
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- vLLM server running (for quiz generation)
-uv (recommended) or pip

### Installation

1. **Clone and navigate to the project:**
   ```bash
   cd courses_training_app
   ```

2. **Create virtual environment:**
   ```bash
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   uv pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your vLLM configuration
   ```

5. **Initialize the database:**
   ```bash
   python -c "from app.database import init_db; init_db()"
   ```

### Running the Application

1. **Start the FastAPI server:**
   ```bash
   python -m app.main
   # Or: uvicorn app.main:app --reload
   ```

2. **Access the application:**
   - Web UI: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## 🔧 vLLM Setup

### Installing vLLM

```bash
pip install vllm
```

### Starting vLLM Server

```bash
# For a single GPU
python -m vllm.entrypoints.openai.api_server \
    --model meta-llama/Llama-2-7b-chat-hf \
    --host 0.0.0.0 \
    --port 8000

# For multiple GPUs
python -m vllm.entrypoints.openai.api_server \
    --model meta-llama/Llama-2-7b-chat-hf \
    --host 0.0.0.0 \
    --port 8000 \
    --tensor-parallel-size 4
```

### Supported Models

vLLM supports various models including:
- Llama 2 (7B, 13B, 70B)
- Mistral
- Falcon
- And many more through Hugging Face

Update `VLLM_MODEL` in `.env` to use your preferred model.

## 📡 API Endpoints

### Courses
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/courses` | List all courses |
| POST | `/api/courses` | Create a new course |
| GET | `/api/courses/{id}` | Get course details |
| PATCH | `/api/courses/{id}` | Update a course |
| DELETE | `/api/courses/{id}` | Delete a course |
| GET | `/api/courses/{id}/statistics` | Get course statistics |

### Documents
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/courses/{course_id}/documents` | List course documents |
| POST | `/api/courses/{course_id}/documents/upload` | Upload a document |
| GET | `/api/courses/{course_id}/documents/{id}` | Get document details |
| POST | `/api/courses/{course_id}/documents/{id}/extract-text` | Extract text |
| DELETE | `/api/courses/{course_id}/documents/{id}` | Delete document |

### Quizzes
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/courses/{course_id}/quizzes` | List course quizzes |
| POST | `/api/courses/{course_id}/quizzes/generate` | Generate quiz with AI |
| GET | `/api/courses/{course_id}/quizzes/{id}` | Get quiz details |
| GET | `/api/courses/{course_id}/quizzes/{id}/take` | Get quiz for taking |
| POST | `/api/courses/{course_id}/quizzes/{id}/submit` | Submit quiz answers |
| DELETE | `/api/courses/{course_id}/quizzes/{id}` | Delete quiz |

## 📖 Usage Guide

### Creating a Course

1. Navigate to the dashboard
2. Click "Create New Course"
3. Enter course title and description
4. Click "Create Course"

### Uploading Documents

1. Open a course
2. Go to the "Documents" tab
3. Click "Upload Document"
4. Select a PDF, DOCX, or TXT file
5. The system will automatically extract text for quiz generation

### Generating Quizzes

1. Open a course with uploaded documents
2. Click "Generate Quiz" or go to "Quizzes" tab
3. Configure quiz settings:
   - Title
   - Number of questions (1-50)
   - Difficulty (Easy, Medium, Hard)
4. Click "Generate Quiz"
5. Wait for AI to generate questions from your materials

### Taking Quizzes

1. Click "Take Quiz" on any quiz card
2. Answer questions by selecting options
3. Use the question navigator to jump between questions
4. Review and submit when ready
5. View your score and detailed results

## 🛠️ Development

### Running in Development Mode

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Database Migrations

```bash
# Generate migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

### Testing

```bash
# Run tests (when implemented)
pytest
```

## 📦 Dependencies

### Core
- **FastAPI** - Web framework
- **SQLAlchemy** - Database ORM
- **Pydantic** - Data validation

### AI & ML
- **vLLM** - High-throughput LLM serving
- **OpenAI** - OpenAI-compatible client

### Document Processing
- **PyPDF2** - PDF text extraction
- **python-docx** - Word document parsing

### Frontend
- **Bootstrap 5** - CSS framework
- **jQuery** - JavaScript library
- **Jinja2** - Templating engine

## 🔐 Production Deployment

### Security Considerations

1. **Change `SECRET_KEY`** in `.env`
2. **Use PostgreSQL** instead of SQLite
3. **Enable HTTPS**
4. **Set `DEBUG=False`**
5. **Configure CORS** properly
6. **Use environment variables** for sensitive data

### Docker Deployment

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 📄 License

This project is open source and available under the MIT License.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📞 Support

For issues and questions:
- Open a GitHub issue
- Check the API documentation at `/docs`

---

Built with ❤️ using FastAPI, vLLM, and Bootstrap

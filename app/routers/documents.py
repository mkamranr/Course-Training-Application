"""
Document management API endpoints.
"""
import os
import shutil
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path

from app.database import get_db
from app.crud import (
    get_documents_by_course, get_document_by_id, 
    create_document, delete_document, update_document_text
)
from app.schemas import (
    DocumentResponse, DocumentUploadResponse, ErrorResponse
)
from app.services.document_parser import DocumentParser


router = APIRouter(prefix="/api/courses/{course_id}/documents", tags=["Documents"])

# Configuration for uploaded files storage
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "media/uploads")


@router.get("", response_model=List[DocumentResponse])
async def list_course_documents(
    course_id: int,
    db: AsyncSession = Depends(get_db)
):
    """List all documents for a course."""
    documents = await get_documents_by_course(db, course_id)
    
    # Add computed field for response
    return [
        DocumentResponse(
            id=doc.id,
            course_id=doc.course_id,
            filename=doc.filename,
            file_path=doc.file_path,
            file_type=doc.file_type,
            file_size=doc.file_size,
            extracted_text=doc.extracted_text,
            created_at=doc.created_at,
            has_extracted_text=bool(doc.extracted_text and len(doc.extracted_text) > 0)
        )
        for doc in documents
    ]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    course_id: int,
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get document details."""
    document = await get_document_by_id(db, document_id)
    
    if not document or document.course_id != course_id:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return DocumentResponse(
        id=document.id,
        course_id=document.course_id,
        filename=document.filename,
        file_path=document.file_path,
        file_type=document.file_type,
        file_size=document.file_size,
        extracted_text=document.extracted_text,
        created_at=document.created_at,
        has_extracted_text=bool(document.extracted_text and len(document.extracted_text) > 0)
    )


@router.post("/upload", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    course_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a document to a course.
    
    Supported file types: PDF, DOCX, TXT
    """
    # Validate file type
    file_type = DocumentParser.get_file_type(file.filename)
    
    if not file_type:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported types: PDF, DOCX, TXT"
        )
    
    try:
        # Ensure upload directory exists
        upload_path = Path(UPLOAD_DIR)
        upload_path.mkdir(parents=True, exist_ok=True)
        
        # Create safe filename
        safe_filename = f"{course_id}_{int(Path(file.filename).stem.timestamp())}_{file.filename}"
        file_path = upload_path / safe_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Create document record
        document = await create_document(
            db=db,
            course_id=course_id,
            filename=file.filename,
            file_path=str(file_path),
            file_type=file_type,
            file_size=file_size
        )
        
        return DocumentUploadResponse(
            message="Document uploaded successfully",
            document=DocumentResponse(
                id=document.id,
                course_id=document.course_id,
                filename=document.filename,
                file_path=document.file_path,
                file_type=document.file_type,
                file_size=document.file_size,
                extracted_text=document.extracted_text,
                created_at=document.created_at,
                has_extracted_text=False
            )
        )
        
    except Exception as e:
        # Clean up file if creation failed
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload document: {str(e)}"
        )
    finally:
        await file.close()


@router.post("/{document_id}/extract-text", response_model=DocumentResponse)
async def extract_text_from_document(
    course_id: int,
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Extract text content from a document.
    
    This endpoint triggers text extraction from the uploaded document.
    """
    document = await get_document_by_id(db, document_id)
    
    if not document or document.course_id != course_id:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="Document file not found on disk")
    
    try:
        # Parse document and extract text
        extracted_text, page_count = DocumentParser.parse_document(
            document.file_path,
            document.file_type
        )
        
        # Clean the extracted text
        cleaned_text = DocumentParser.clean_extracted_text(extracted_text)
        
        # Update document with extracted text
        updated_doc = await update_document_text(db, document_id, cleaned_text)
        
        return DocumentResponse(
            id=updated_doc.id,
            course_id=updated_doc.course_id,
            filename=updated_doc.filename,
            file_path=updated_doc.file_path,
            file_type=updated_doc.file_type,
            file_size=updated_doc.file_size,
            extracted_text=updated_doc.extracted_text,
            created_at=updated_doc.created_at,
            has_extracted_text=bool(updated_doc.extracted_text)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract text: {str(e)}"
        )


@router.post("/extract-all", response_model=dict)
async def extract_text_from_all_documents(
    course_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Extract text from all documents in a course.
    
    Returns summary of extraction results.
    """
    documents = await get_documents_by_course(db, course_id)
    
    results = {
        "total_documents": len(documents),
        "successful": 0,
        "failed": 0,
        "already_processed": 0,
        "details": []
    }
    
    for document in documents:
        if document.extracted_text and len(document.extracted_text) > 100:
            results["already_processed"] += 1
            results["details"].append({
                "document_id": document.id,
                "filename": document.filename,
                "status": "already_processed"
            })
            continue
        
        if not os.path.exists(document.file_path):
            results["failed"] += 1
            results["details"].append({
                "document_id": document.id,
                "filename": document.filename,
                "status": "file_not_found"
            })
            continue
        
        try:
            extracted_text, _ = DocumentParser.parse_document(
                document.file_path,
                document.file_type
            )
            cleaned_text = DocumentParser.clean_extracted_text(extracted_text)
            
            await update_document_text(db, document.id, cleaned_text)
            
            results["successful"] += 1
            results["details"].append({
                "document_id": document.id,
                "filename": document.filename,
                "status": "success",
                "text_length": len(cleaned_text)
            })
            
        except Exception as e:
            results["failed"] += 1
            results["details"].append({
                "document_id": document.id,
                "filename": document.filename,
                "status": "failed",
                "error": str(e)
            })
    
    return results


@router.delete("/{document_id}", status_code=204)
async def delete_document_file(
    course_id: int,
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a document and its file."""
    document = await get_document_by_id(db, document_id)
    
    if not document or document.course_id != course_id:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete the file from disk
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except Exception as e:
        # Log but don't fail - maybe file was already deleted
        pass
    
    # Delete the database record
    success = await delete_document(db, document_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete document")
    
    return None

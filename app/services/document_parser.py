"""
Document parsing service for extracting text from various file formats.
"""
import os
import io
from typing import Optional, Tuple
from pathlib import Path
import PyPDF2
from docx import Document as DocxDocument


class DocumentParser:
    """Service for parsing different document formats."""
    
    SUPPORTED_TYPES = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "txt": "text/plain"
    }
    
    @staticmethod
    def get_file_type(filename: str) -> Optional[str]:
        """Get the file type from filename extension."""
        ext = Path(filename).suffix.lower()
        type_map = {
            ".pdf": "pdf",
            ".docx": "docx",
            ".txt": "txt"
        }
        return type_map.get(ext)
    
    @staticmethod
    def is_supported(filename: str) -> bool:
        """Check if the file type is supported."""
        return DocumentParser.get_file_type(filename) is not None
    
    @classmethod
    def parse_document(cls, file_path: str, file_type: str) -> Tuple[str, int]:
        """
        Parse a document and extract its text content.
        
        Args:
            file_path: Path to the document file
            file_type: Type of document (pdf, docx, txt)
        
        Returns:
            Tuple of (extracted_text, number_of_pages/sections)
        
        Raises:
            ValueError: If file type is not supported or parsing fails
        """
        if not os.path.exists(file_path):
            raise ValueError(f"File not found: {file_path}")
        
        parsers = {
            "pdf": cls._parse_pdf,
            "docx": cls._parse_docx,
            "txt": cls._parse_txt
        }
        
        parser = parsers.get(file_type)
        if not parser:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        return parser(file_path)
    
    @staticmethod
    def _parse_pdf(file_path: str) -> Tuple[str, int]:
        """
        Parse a PDF file and extract text.
        
        Args:
            file_path: Path to the PDF file
        
        Returns:
            Tuple of (extracted_text, number_of_pages)
        """
        text_content = []
        num_pages = 0
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_content.append(f"[Page {page_num + 1}]\n{page_text}")
                    except Exception as e:
                        # Skip problematic pages but continue
                        text_content.append(f"[Page {page_num + 1}] [Error extracting text]")
                        continue
                
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {str(e)}")
        
        full_text = "\n\n".join(text_content)
        return full_text, num_pages
    
    @staticmethod
    def _parse_docx(file_path: str) -> Tuple[str, int]:
        """
        Parse a Word document and extract text.
        
        Args:
            file_path: Path to the DOCX file
        
        Returns:
            Tuple of (extracted_text, number_of_paragraphs)
        """
        text_content = []
        num_paragraphs = 0
        
        try:
            doc = DocxDocument(file_path)
            
            for para_num, paragraph in enumerate(doc.paragraphs):
                para_text = paragraph.text.strip()
                if para_text:
                    text_content.append(para_text)
                    num_paragraphs += 1
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        cell_text = cell.text.strip()
                        if cell_text:
                            row_text.append(cell_text)
                    if row_text:
                        text_content.append(" | ".join(row_text))
                        num_paragraphs += 1
                        
        except Exception as e:
            raise ValueError(f"Failed to parse DOCX: {str(e)}")
        
        full_text = "\n\n".join(text_content)
        return full_text, num_paragraphs
    
    @staticmethod
    def _parse_txt(file_path: str) -> Tuple[str, int]:
        """
        Parse a text file and extract content.
        
        Args:
            file_path: Path to the TXT file
        
        Returns:
            Tuple of (extracted_content, number_of_lines)
        """
        text_content = []
        num_lines = 0
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                for line_num, line in enumerate(file, 1):
                    stripped_line = line.rstrip('\n\r')
                    if stripped_line.strip():  # Only non-empty lines
                        text_content.append(stripped_line)
                        num_lines += 1
                    
                    # Add page breaks every 50 lines for very long documents
                    if line_num % 50 == 0:
                        text_content.append("[Page Break]")
        
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, 'r', encoding='latin-1') as file:
                for line_num, line in enumerate(file, 1):
                    stripped_line = line.rstrip('\n\r')
                    if stripped_line.strip():
                        text_content.append(stripped_line)
                        num_lines += 1
        
        except Exception as e:
            raise ValueError(f"Failed to parse TXT: {str(e)}")
        
        full_text = "\n".join(text_content)
        return full_text, num_lines
    
    @classmethod
    def truncate_for_context(cls, text: str, max_chars: int = 15000) -> str:
        """
        Truncate text to fit within context window limits.
        
        Args:
            text: The full text to potentially truncate
            max_chars: Maximum number of characters to keep
        
        Returns:
            Truncated text with ellipsis indicator
        """
        if len(text) <= max_chars:
            return text
        
        # Keep the beginning and end, but truncate middle
        keep_start = max_chars // 2
        keep_end = max_chars - keep_start
        
        truncated = text[:keep_start] + "\n\n[... content truncated for processing ...]\n\n" + text[-keep_end:]
        return truncated
    
    @classmethod
    def clean_extracted_text(cls, text: str) -> str:
        """
        Clean and normalize extracted text.
        
        Args:
            text: Raw extracted text
        
        Returns:
            Cleaned text ready for LLM processing
        """
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Remove excessive spaces
            cleaned_line = ' '.join(line.split())
            if cleaned_line.strip():
                cleaned_lines.append(cleaned_line)
        
        # Join with proper paragraph breaks
        cleaned_text = '\n\n'.join(cleaned_lines)
        
        # Remove page break markers for cleaner processing
        cleaned_text = cleaned_text.replace('[Page Break]', '')
        cleaned_text = cleaned_text.replace('[Page ', '')
        cleaned_text = cleaned_text.replace(']\n', '\n')
        
        return cleaned_text.strip()

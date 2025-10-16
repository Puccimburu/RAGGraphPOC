"""
Extract text from PDF documents.
Uses PyPDF2 as primary, pdfplumber as fallback.
"""

import PyPDF2
import pdfplumber
from pathlib import Path

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract all text from a PDF file.
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        str: Extracted text content
    """
    text = ""
    
    # Try PyPDF2 first
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"PyPDF2 failed: {e}, trying pdfplumber...")
        
        # Fallback to pdfplumber
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"pdfplumber also failed: {e}")
            return ""
    
    return text.strip()


def extract_metadata_from_pdf(pdf_path: str) -> dict:
    """
    Extract basic metadata from PDF.
    
    Returns:
        dict: Metadata like page count, file size, etc.
    """
    try:
        file_size = Path(pdf_path).stat().st_size
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            page_count = len(pdf_reader.pages)
            
            metadata = pdf_reader.metadata if pdf_reader.metadata else {}
            
            return {
                'page_count': page_count,
                'file_size': file_size,
                'title': metadata.get('/Title', ''),
                'author': metadata.get('/Author', ''),
                'creation_date': metadata.get('/CreationDate', '')
            }
    except Exception as e:
        print(f"Error extracting metadata: {e}")
        return {}
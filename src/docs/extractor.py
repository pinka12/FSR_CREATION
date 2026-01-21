"""
Document extraction module.
Handles PDF, DOCX, and image files with OCR support.
"""

import os
from typing import Optional
from pathlib import Path
import logging

# PDF handling
import fitz  # PyMuPDF

# DOCX handling
from docx import Document

# OCR (optional)
try:
    import pytesseract
    import cv2
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

logger = logging.getLogger("insurance_claim_processor")


class DocumentExtractor:
    """Extracts text from various document formats."""
    
    SUPPORTED_FORMATS = {'.pdf', '.docx', '.doc', '.png', '.jpg', '.jpeg', '.tiff', '.bmp'}
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Initialize the document extractor.
        
        Args:
            tesseract_path: Path to tesseract executable (for OCR on Windows)
        """
        if tesseract_path and OCR_AVAILABLE:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
    
    def extract(self, file_path: str) -> str:
        """
        Extract text from a document.
        
        Args:
            file_path: Path to the document file
        
        Returns:
            Extracted text as string
        
        Raises:
            ValueError: If file format is not supported
            FileNotFoundError: If file does not exist
        """
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_ext = Path(file_path).suffix.lower()
        logger.debug(f"Extracting from file: {file_path} (type: {file_ext})")
        
        if file_ext not in self.SUPPORTED_FORMATS:
            logger.error(f"Unsupported file format: {file_ext}")
            raise ValueError(f"Unsupported file format: {file_ext}")
        
        # Route to appropriate extraction method
        if file_ext == '.pdf':
            result = self._extract_pdf(file_path)
        elif file_ext in {'.docx', '.doc'}:
            result = self._extract_docx(file_path)
        elif file_ext in {'.png', '.jpg', '.jpeg', '.tiff', '.bmp'}:
            result = self._extract_image(file_path)
        else:
            logger.error(f"Unsupported file format: {file_ext}")
            raise ValueError(f"Unsupported file format: {file_ext}")
        
        logger.info(f"Extracted {len(result)} characters from {os.path.basename(file_path)}")
        return result
    
    def _extract_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file.
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            Extracted text
        """
        try:
            logger.debug(f"Opening PDF: {file_path}")
            doc = fitz.open(file_path)
            text = ""
            page_count = len(doc)
            logger.debug(f"PDF has {page_count} pages")
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                page_text = page.get_text()
                text += page_text
                logger.debug(f"Page {page_num + 1}/{page_count}: extracted {len(page_text)} characters")
            
            doc.close()
            logger.info(f"Successfully extracted {len(text)} characters from PDF")
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting PDF: {str(e)}", exc_info=True)
            raise Exception(f"Error extracting PDF: {str(e)}")
    
    def _extract_docx(self, file_path: str) -> str:
        """
        Extract text from DOCX file.
        
        Args:
            file_path: Path to DOCX file
        
        Returns:
            Extracted text
        """
        try:
            logger.debug(f"Opening DOCX: {file_path}")
            doc = Document(file_path)
            text = ""
            
            # Extract text from paragraphs
            para_count = len(doc.paragraphs)
            logger.debug(f"DOCX has {para_count} paragraphs")
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # Extract text from tables
            table_count = len(doc.tables)
            logger.debug(f"DOCX has {table_count} tables")
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + "\t"
                    text += "\n"
            
            logger.info(f"Successfully extracted {len(text)} characters from DOCX")
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting DOCX: {str(e)}", exc_info=True)
            raise Exception(f"Error extracting DOCX: {str(e)}")
    
    def _extract_image(self, file_path: str) -> str:
        """
        Extract text from image using OCR.
        
        Args:
            file_path: Path to image file
        
        Returns:
            Extracted text
        """
        if not OCR_AVAILABLE:
            logger.error("OCR not available - pytesseract or opencv-python missing")
            raise Exception("OCR not available. Install pytesseract and opencv-python.")
        
        try:
            logger.debug(f"Processing image with OCR: {file_path}")
            # Read image
            img = cv2.imread(file_path)
            
            # Convert to grayscale for better OCR results
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            logger.debug("Applied grayscale conversion")
            
            # Apply thresholding to preprocess the image
            gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
            logger.debug("Applied threshold preprocessing")
            
            # Perform OCR
            text = pytesseract.image_to_string(gray)
            logger.info(f"Successfully extracted {len(text)} characters from image with OCR")
            
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting image: {str(e)}", exc_info=True)
            raise Exception(f"Error extracting image: {str(e)}")
    
    @staticmethod
    def get_file_type(file_path: str) -> str:
        """
        Get the file type from file path.
        
        Args:
            file_path: Path to file
        
        Returns:
            File extension without dot (e.g., 'pdf', 'docx')
        """
        return Path(file_path).suffix.lower().lstrip('.')
    
    @staticmethod
    def is_supported(file_path: str) -> bool:
        """
        Check if file format is supported.
        
        Args:
            file_path: Path to file
        
        Returns:
            True if supported, False otherwise
        """
        file_ext = Path(file_path).suffix.lower()
        return file_ext in DocumentExtractor.SUPPORTED_FORMATS

"""
PDF to Image Converter
Converts PDF pages to high-resolution images for better OCR extraction.
"""

import os
import uuid
import logging
from typing import List, Tuple
from pathlib import Path
import fitz  # PyMuPDF

logger = logging.getLogger("insurance_claim_processor")


class PDFToImageConverter:
    """Converts PDF files to high-resolution images."""
    
    def __init__(self, dpi: int = 300, temp_dir: str = "temp/pdf_conversions"):
        """
        Initialize PDF converter.
        
        Args:
            dpi: Resolution for image conversion (default: 300 for high quality)
            temp_dir: Directory to store temporary image files
        """
        self.dpi = dpi
        self.temp_dir = temp_dir
        
        # Create temp directory if it doesn't exist
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def convert_pdf_to_images(self, pdf_path: str) -> List[str]:
        """
        Convert all pages of a PDF to separate image files.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            List of paths to generated image files
            
        Raises:
            Exception: If PDF conversion fails
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        image_paths = []
        doc = None
        
        try:
            logger.info(f"[PDF Converter] Converting PDF to images: {os.path.basename(pdf_path)}")
            doc = fitz.open(pdf_path)
            page_count = len(doc)
            
            logger.info(f"[PDF Converter] PDF has {page_count} page(s)")
            
            # Generate unique prefix for this PDF's images
            pdf_id = str(uuid.uuid4())[:8]
            
            for page_num in range(page_count):
                page = doc[page_num]
                
                # Convert to high-res image
                # Matrix scales the page: dpi/72 (72 is default PDF DPI)
                mat = fitz.Matrix(self.dpi / 72, self.dpi / 72)
                pix = page.get_pixmap(matrix=mat, alpha=False)
                
                # Generate unique filename
                image_filename = f"pdf_{pdf_id}_page_{page_num + 1}.png"
                image_path = os.path.join(self.temp_dir, image_filename)
                
                # Save as PNG
                pix.save(image_path)
                image_paths.append(image_path)
                
                logger.info(f"[PDF Converter]   Page {page_num + 1}/{page_count} → {image_filename}")
            
            logger.info(f"[PDF Converter] ✓ Converted {page_count} page(s) to images")
            return image_paths
            
        except Exception as e:
            logger.error(f"[PDF Converter] Error converting PDF: {str(e)}", exc_info=True)
            # Cleanup any partially created images
            self.cleanup_files(image_paths)
            raise Exception(f"PDF conversion failed: {str(e)}")
        
        finally:
            if doc:
                doc.close()
    
    def cleanup_files(self, file_paths: List[str]) -> None:
        """
        Delete temporary image files.
        
        Args:
            file_paths: List of file paths to delete
        """
        if not file_paths:
            return
        
        deleted_count = 0
        for file_path in file_paths:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    deleted_count += 1
            except Exception as e:
                logger.warning(f"[PDF Converter] Failed to delete temp file {file_path}: {str(e)}")
        
        if deleted_count > 0:
            logger.debug(f"[PDF Converter] Cleaned up {deleted_count} temp file(s)")
    
    @staticmethod
    def is_pdf(file_path: str) -> bool:
        """
        Check if file is a PDF.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if file is a PDF
        """
        return os.path.splitext(file_path)[1].lower() == ".pdf"


def convert_pdf_to_images(pdf_path: str, dpi: int = 300) -> Tuple[List[str], PDFToImageConverter]:
    """
    Utility function to convert PDF to images.
    
    Args:
        pdf_path: Path to PDF file
        dpi: Resolution for conversion
        
    Returns:
        Tuple of (image_paths, converter_instance)
        Return converter instance so caller can cleanup files
    """
    converter = PDFToImageConverter(dpi=dpi)
    image_paths = converter.convert_pdf_to_images(pdf_path)
    return image_paths, converter

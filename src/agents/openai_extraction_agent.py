"""
openai_extraction_agent.py
Agent for extracting structured data from images using OpenAI Responses API (Vision).
Automatically converts PDFs to images for better OCR accuracy.
"""

from typing import Dict, Any, List, Tuple
import json
import base64
import os
import logging
from openai import AsyncOpenAI

from src.utils.pdf_converter import PDFToImageConverter

logger = logging.getLogger("insurance_claim_processor")


class OpenAIExtractionAgent:
    def __init__(self, api_key: str, model_name: str = "gpt-5.1"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model_name = model_name
        self.pdf_converter = PDFToImageConverter(dpi=300)

    def _encode_image(self, image_path: str) -> str:
        """Encode image file as base64."""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")

    def _get_mime_type(self, file_path: str) -> str:
        """Get MIME type based on file extension (images only)."""
        ext = os.path.splitext(file_path)[1].lower()
        if ext in [".jpg", ".jpeg"]:
            return "image/jpeg"
        if ext == ".png":
            return "image/png"
        if ext == ".webp":
            return "image/webp"
        if ext == ".gif":
            return "image/gif"
        # Default to PNG for any other image format
        # Default to PNG for any other image format
        return "image/png"
    
    def _preprocess_files(self, file_paths: List[str]) -> Tuple[List[str], List[str]]:
        """
        Preprocess files: convert PDFs to images for better OCR.
        IMPORTANT: This method NEVER sends PDFs directly to OpenAI.
        All PDFs are converted to images before extraction.
        
        Args:
            file_paths: List of file paths (can include PDFs and images)
            
        Returns:
            Tuple of (processed_paths, temp_files_to_cleanup)
            - processed_paths: All image paths (PDFs converted to images)
            - temp_files_to_cleanup: List of temp files to delete after extraction
            
        Raises:
            Exception: If PDF conversion fails (no fallback to direct PDF sending)
        """
        processed_paths = []
        temp_files = []
        
        for file_path in file_paths:
            if self.pdf_converter.is_pdf(file_path):
                logger.info(f"[OpenAI Agent] Converting PDF to images: {os.path.basename(file_path)}")
                # Convert PDF to images - NO FALLBACK, must succeed or fail
                image_paths = self.pdf_converter.convert_pdf_to_images(file_path)
                processed_paths.extend(image_paths)
                temp_files.extend(image_paths)
                logger.info(f"[OpenAI Agent] ✓ PDF converted to {len(image_paths)} image(s)")
            else:
                # Regular image file
                processed_paths.append(file_path)
        
        return processed_paths, temp_files

    async def extract(
        self,
        image_path,
        prompt: str
    ) -> Dict[str, Any]:
        """
        Extract structured data from image(s) using OpenAI Vision.
        PDFs are automatically converted to images for better OCR accuracy.

        Args:
            image_path: Path to file OR list of paths for multi-page/multi-file extraction
            prompt: Fully-formed extraction prompt (category-specific)

        Returns:
            Parsed JSON dict or error dict
        """
        # Handle both single file and multiple files
        file_paths = [image_path] if isinstance(image_path, str) else image_path
        
        logger.info(f"[OpenAI Agent] Processing {len(file_paths)} file(s): {file_paths}")

        # Validate all files exist
        for fp in file_paths:
            if not os.path.exists(fp):
                return {"success": False, "error": f"File not found: {fp}"}

        # Preprocess: Convert PDFs to images
        processed_paths, temp_files = self._preprocess_files(file_paths)
        logger.info(f"[OpenAI Agent] After preprocessing: {len(processed_paths)} image(s) ready for extraction")

        try:
            logger.info(f"[OpenAI Agent] Calling OpenAI model: {self.model_name} with {len(processed_paths)} image(s)")

            # Build content with prompt first, then all files
            content = [
                {
                    "type": "input_text",
                    "text": prompt
                }
            ]
            
            # Add each file to content (ALL as images now)
            for fp in processed_paths:
                file_base64 = self._encode_image(fp)
                mime_type = self._get_mime_type(fp)
                
                # Send all as images (better OCR)
                content.append({
                    "type": "input_image",
                    "image_url": f"data:{mime_type};base64,{file_base64}"
                })

            response = await self.client.responses.create(
                model=self.model_name,
                input=[
                    {
                        "role": "user",
                        "content": content
                    }
                ]
            )

            response_text = response.output_text

            logger.info("[OpenAI Agent] ===== RAW RESPONSE =====")
            logger.info(response_text)

            try:
                parsed = json.loads(response_text)

                return {
                    "success": True,
                    "data": parsed
                }

            except json.JSONDecodeError as e:
                logger.error(f"[OpenAI Agent] JSON parse error: {str(e)}")
                return {
                    "success": False,
                    "error": "Invalid JSON returned by OpenAI",
                    "raw": response_text
                }

        except Exception as e:
            logger.error(f"[OpenAI Agent] OpenAI API error: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
        
        finally:
            # Cleanup temporary files
            if temp_files:
                logger.info(f"[OpenAI Agent] Cleaning up {len(temp_files)} temporary file(s)")
                self.pdf_converter.cleanup_files(temp_files)

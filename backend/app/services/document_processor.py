"""
Document processing service for handling multiple file formats
"""
import io
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import PyPDF2
import fitz  # PyMuPDF
from docx import Document as DocxDocument
import pandas as pd
from PIL import Image
import pytesseract
import aiofiles

from ..models.enums import DocumentType, ImageFormat
from ..models.schemas import BaseSchema
from ..core.exceptions import DocumentProcessingError, FileFormatError
from ..utils.helpers import (
    detect_file_type, chunk_text, normalize_text, 
    resize_image, extract_text_from_image_metadata
)
from ..utils.logger import get_logger, PerformanceTimer

logger = get_logger(__name__)


class DocumentChunk(BaseSchema):
    """Represents a processed document chunk"""
    content: str
    metadata: Dict[str, Any]
    chunk_id: str
    document_id: str
    chunk_index: int
    char_count: int
    word_count: int


class ProcessedDocument(BaseSchema):
    """Represents a fully processed document"""
    document_id: str
    filename: str
    document_type: DocumentType
    chunks: List[DocumentChunk]
    metadata: Dict[str, Any]
    processing_time: float
    total_chunks: int
    total_chars: int
    total_words: int


class DocumentProcessor:
    """Main document processing service"""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        max_image_size: tuple = (1024, 1024)
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.max_image_size = max_image_size
        
        # OCR configuration (if tesseract is available)
        self.ocr_available = self._check_ocr_availability()
        
        logger.info(
            "Document processor initialized",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            max_image_size=max_image_size,
            ocr_available=self.ocr_available
        )
    
    def _check_ocr_availability(self) -> bool:
        """Check if OCR is available"""
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            logger.warning("OCR (tesseract) not available, image text extraction will be limited")
            return False
    
    async def process_document(
        self,
        file_content: bytes,
        filename: str,
        document_id: str,
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> ProcessedDocument:
        """
        Process a document and extract text chunks
        
        Args:
            file_content: Raw file content
            filename: Original filename
            document_id: Unique document identifier
            additional_metadata: Additional metadata to include
            
        Returns:
            ProcessedDocument with extracted chunks
            
        Raises:
            DocumentProcessingError: If processing fails
        """
        with PerformanceTimer(logger, f"document_processing_{filename}"):
            try:
                # Detect file type
                document_type = detect_file_type(file_content, filename)
                
                # Extract text based on document type
                if document_type == DocumentType.PDF:
                    text_content, metadata = await self._process_pdf(file_content)
                elif document_type == DocumentType.DOCX:
                    text_content, metadata = await self._process_docx(file_content)
                elif document_type == DocumentType.TXT:
                    text_content, metadata = await self._process_text(file_content)
                elif document_type == DocumentType.XLSX:
                    text_content, metadata = await self._process_excel(file_content)
                elif document_type == DocumentType.CSV:
                    text_content, metadata = await self._process_csv(file_content)
                elif document_type == DocumentType.IMAGE:
                    text_content, metadata = await self._process_image(file_content)
                else:
                    raise DocumentProcessingError(f"Unsupported document type: {document_type}")
                
                # Normalize text
                text_content = normalize_text(text_content)
                
                if not text_content.strip():
                    raise DocumentProcessingError("No text content extracted from document")
                
                # Create chunks
                chunks = await self._create_chunks(text_content, document_id, metadata)
                
                # Calculate statistics
                total_chars = sum(chunk.char_count for chunk in chunks)
                total_words = sum(chunk.word_count for chunk in chunks)
                
                # Combine metadata
                combined_metadata = {
                    "filename": filename,
                    "document_type": document_type.value,
                    "file_size": len(file_content),
                    **metadata,
                    **(additional_metadata or {})
                }
                
                logger.info(
                    "Document processed successfully",
                    document_id=document_id,
                    filename=filename,
                    document_type=document_type.value,
                    chunks_created=len(chunks),
                    total_chars=total_chars,
                    total_words=total_words
                )
                
                return ProcessedDocument(
                    document_id=document_id,
                    filename=filename,
                    document_type=document_type,
                    chunks=chunks,
                    metadata=combined_metadata,
                    processing_time=0,  # Will be set by PerformanceTimer
                    total_chunks=len(chunks),
                    total_chars=total_chars,
                    total_words=total_words
                )
                
            except Exception as e:
                logger.error(
                    "Document processing failed",
                    document_id=document_id,
                    filename=filename,
                    error=str(e)
                )
                raise DocumentProcessingError(f"Failed to process document: {str(e)}")
    
    async def _process_pdf(self, file_content: bytes) -> Tuple[str, Dict[str, Any]]:
        """Process PDF document"""
        text_content = ""
        metadata = {"pages": 0, "pdf_metadata": {}}
        
        try:
            # Try PyMuPDF first (better for complex PDFs)
            pdf_doc = fitz.open(stream=file_content, filetype="pdf")
            
            pages_text = []
            for page_num in range(pdf_doc.page_count):
                page = pdf_doc[page_num]
                page_text = page.get_text()
                if page_text.strip():
                    pages_text.append(page_text)
            
            text_content = "\n\n".join(pages_text)
            metadata["pages"] = pdf_doc.page_count
            metadata["pdf_metadata"] = dict(pdf_doc.metadata)
            
            pdf_doc.close()
            
        except Exception as e:
            logger.warning(f"PyMuPDF failed, trying PyPDF2: {str(e)}")
            
            # Fallback to PyPDF2
            try:
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
                
                pages_text = []
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text.strip():
                        pages_text.append(page_text)
                
                text_content = "\n\n".join(pages_text)
                metadata["pages"] = len(pdf_reader.pages)
                
                if pdf_reader.metadata:
                    metadata["pdf_metadata"] = dict(pdf_reader.metadata)
                    
            except Exception as e2:
                raise DocumentProcessingError(f"Failed to process PDF with both PyMuPDF and PyPDF2: {str(e2)}")
        
        if not text_content.strip():
            raise DocumentProcessingError("No text content found in PDF")
        
        return text_content, metadata
    
    async def _process_docx(self, file_content: bytes) -> Tuple[str, Dict[str, Any]]:
        """Process DOCX document"""
        try:
            doc = DocxDocument(io.BytesIO(file_content))
            
            paragraphs = []
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if text:
                    paragraphs.append(text)
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        cell_text = cell.text.strip()
                        if cell_text:
                            row_text.append(cell_text)
                    if row_text:
                        paragraphs.append(" | ".join(row_text))
            
            text_content = "\n\n".join(paragraphs)
            
            metadata = {
                "paragraphs": len(doc.paragraphs),
                "tables": len(doc.tables),
            }
            
            # Extract document properties if available
            if hasattr(doc, 'core_properties'):
                props = doc.core_properties
                metadata["docx_metadata"] = {
                    "author": props.author,
                    "title": props.title,
                    "subject": props.subject,
                    "created": str(props.created) if props.created else None,
                    "modified": str(props.modified) if props.modified else None,
                }
            
            return text_content, metadata
            
        except Exception as e:
            raise DocumentProcessingError(f"Failed to process DOCX: {str(e)}")
    
    async def _process_text(self, file_content: bytes) -> Tuple[str, Dict[str, Any]]:
        """Process plain text document"""
        try:
            # Try different encodings
            for encoding in ['utf-8', 'utf-16', 'latin-1', 'cp1252']:
                try:
                    text_content = file_content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise DocumentProcessingError("Could not decode text file with any common encoding")
            
            lines = text_content.split('\n')
            metadata = {
                "encoding": encoding,
                "lines": len(lines),
                "empty_lines": sum(1 for line in lines if not line.strip())
            }
            
            return text_content, metadata
            
        except Exception as e:
            raise DocumentProcessingError(f"Failed to process text file: {str(e)}")
    
    async def _process_excel(self, file_content: bytes) -> Tuple[str, Dict[str, Any]]:
        """Process Excel document"""
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(io.BytesIO(file_content))
            
            sheets_text = []
            sheets_metadata = {}
            
            for sheet_name in excel_file.sheet_names:
                df = excel_file.parse(sheet_name)
                
                # Convert dataframe to text representation
                sheet_text = f"Sheet: {sheet_name}\n"
                sheet_text += df.to_string(index=False, na_rep='')
                sheets_text.append(sheet_text)
                
                sheets_metadata[sheet_name] = {
                    "rows": len(df),
                    "columns": len(df.columns),
                    "column_names": list(df.columns)
                }
            
            text_content = "\n\n".join(sheets_text)
            
            metadata = {
                "sheets": len(excel_file.sheet_names),
                "sheet_names": excel_file.sheet_names,
                "sheets_metadata": sheets_metadata
            }
            
            return text_content, metadata
            
        except Exception as e:
            raise DocumentProcessingError(f"Failed to process Excel file: {str(e)}")
    
    async def _process_csv(self, file_content: bytes) -> Tuple[str, Dict[str, Any]]:
        """Process CSV document"""
        try:
            # Try different encodings
            for encoding in ['utf-8', 'utf-16', 'latin-1', 'cp1252']:
                try:
                    text_data = file_content.decode(encoding)
                    df = pd.read_csv(io.StringIO(text_data))
                    break
                except (UnicodeDecodeError, pd.errors.ParserError):
                    continue
            else:
                raise DocumentProcessingError("Could not parse CSV file")
            
            # Convert to text representation
            text_content = df.to_string(index=False, na_rep='')
            
            metadata = {
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": list(df.columns),
                "encoding": encoding
            }
            
            return text_content, metadata
            
        except Exception as e:
            raise DocumentProcessingError(f"Failed to process CSV file: {str(e)}")
    
    async def _process_image(self, file_content: bytes) -> Tuple[str, Dict[str, Any]]:
        """Process image document with OCR"""
        try:
            # Load image
            image = Image.open(io.BytesIO(file_content))
            
            metadata = {
                "image_format": image.format,
                "image_mode": image.mode,
                "image_size": image.size,
                "has_ocr": False
            }
            
            text_content = ""
            
            # Extract metadata text first
            metadata_text = extract_text_from_image_metadata(io.BytesIO(file_content))
            if metadata_text:
                text_content += f"Image metadata: {metadata_text}\n\n"
            
            # OCR extraction if available
            if self.ocr_available:
                try:
                    # Resize image if too large
                    if image.size[0] > self.max_image_size[0] or image.size[1] > self.max_image_size[1]:
                        image.thumbnail(self.max_image_size, Image.Resampling.LANCZOS)
                    
                    # Convert to RGB if necessary
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    
                    # Perform OCR
                    ocr_text = pytesseract.image_to_string(image)
                    if ocr_text.strip():
                        text_content += f"Extracted text: {ocr_text}"
                        metadata["has_ocr"] = True
                        
                except Exception as ocr_error:
                    logger.warning(f"OCR extraction failed: {str(ocr_error)}")
            
            # If no text extracted, provide image description
            if not text_content.strip():
                text_content = f"Image file: {image.format} format, {image.size[0]}x{image.size[1]} pixels, {image.mode} mode"
            
            return text_content, metadata
            
        except Exception as e:
            raise DocumentProcessingError(f"Failed to process image: {str(e)}")
    
    async def _create_chunks(
        self,
        text_content: str,
        document_id: str,
        base_metadata: Dict[str, Any]
    ) -> List[DocumentChunk]:
        """Create text chunks from content"""
        text_chunks = chunk_text(
            text_content,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        
        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunk_metadata = {
                **base_metadata,
                "chunk_index": i,
                "total_chunks": len(text_chunks)
            }
            
            chunk = DocumentChunk(
                content=chunk_text,
                metadata=chunk_metadata,
                chunk_id=f"{document_id}_chunk_{i}",
                document_id=document_id,
                chunk_index=i,
                char_count=len(chunk_text),
                word_count=len(chunk_text.split())
            )
            chunks.append(chunk)
        
        return chunks
    
    async def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats"""
        formats = [doc_type.value for doc_type in DocumentType]
        return formats
    
    async def estimate_processing_time(self, file_size: int, document_type: DocumentType) -> float:
        """Estimate processing time based on file size and type"""
        # Basic estimation (in seconds)
        base_times = {
            DocumentType.TXT: 0.1,
            DocumentType.CSV: 0.2,
            DocumentType.DOCX: 0.5,
            DocumentType.XLSX: 1.0,
            DocumentType.PDF: 2.0,
            DocumentType.IMAGE: 3.0 if self.ocr_available else 0.1
        }
        
        base_time = base_times.get(document_type, 1.0)
        size_factor = file_size / (1024 * 1024)  # Size in MB
        
        return base_time * (1 + size_factor * 0.1)

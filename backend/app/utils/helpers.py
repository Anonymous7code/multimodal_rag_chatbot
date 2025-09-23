"""
Helper utilities for the application
"""
import hashlib
import mimetypes
import tempfile
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Callable
from functools import wraps
import aiofiles
import magic
from PIL import Image
from ..models.enums import DocumentType, ImageFormat
from ..core.exceptions import FileFormatError, FileSizeError


def get_file_hash(file_content: bytes) -> str:
    """Generate SHA-256 hash of file content"""
    return hashlib.sha256(file_content).hexdigest()


def detect_file_type(file_content: bytes, filename: str) -> DocumentType:
    """
    Detect file type from content and filename
    
    Args:
        file_content: Raw file content
        filename: Original filename
    
    Returns:
        DocumentType enum value
        
    Raises:
        FileFormatError: If file type is not supported
    """
    # Use python-magic for MIME type detection
    mime_type = magic.from_buffer(file_content, mime=True)
    file_extension = Path(filename).suffix.lower().lstrip('.')
    
    # Map MIME types and extensions to DocumentType
    type_mapping = {
        # PDF
        'application/pdf': DocumentType.PDF,
        'pdf': DocumentType.PDF,
        
        # Word documents
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': DocumentType.DOCX,
        'application/msword': DocumentType.DOCX,
        'docx': DocumentType.DOCX,
        'doc': DocumentType.DOCX,
        
        # Text files
        'text/plain': DocumentType.TXT,
        'text/markdown': DocumentType.TXT,
        'txt': DocumentType.TXT,
        'md': DocumentType.TXT,
        
        # Excel files
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': DocumentType.XLSX,
        'application/vnd.ms-excel': DocumentType.XLSX,
        'xlsx': DocumentType.XLSX,
        'xls': DocumentType.XLSX,
        
        # CSV
        'text/csv': DocumentType.CSV,
        'application/csv': DocumentType.CSV,
        'csv': DocumentType.CSV,
        
        # Images
        'image/jpeg': DocumentType.IMAGE,
        'image/jpg': DocumentType.IMAGE,
        'image/png': DocumentType.IMAGE,
        'image/gif': DocumentType.IMAGE,
        'image/bmp': DocumentType.IMAGE,
        'image/webp': DocumentType.IMAGE,
        'jpg': DocumentType.IMAGE,
        'jpeg': DocumentType.IMAGE,
        'png': DocumentType.IMAGE,
        'gif': DocumentType.IMAGE,
        'bmp': DocumentType.IMAGE,
        'webp': DocumentType.IMAGE,
    }
    
    # Try MIME type first, then extension
    document_type = type_mapping.get(mime_type) or type_mapping.get(file_extension)
    
    if not document_type:
        raise FileFormatError(
            f"Unsupported file format. MIME: {mime_type}, Extension: {file_extension}",
            details={"mime_type": mime_type, "extension": file_extension, "filename": filename}
        )
    
    return document_type


def validate_file_size(file_size: int, max_size_mb: int = 50) -> None:
    """
    Validate file size against maximum allowed size
    
    Args:
        file_size: File size in bytes
        max_size_mb: Maximum allowed size in MB
        
    Raises:
        FileSizeError: If file size exceeds limit
    """
    max_size_bytes = max_size_mb * 1024 * 1024
    if file_size > max_size_bytes:
        raise FileSizeError(
            f"File size {file_size} bytes exceeds maximum allowed size of {max_size_bytes} bytes",
            details={"file_size": file_size, "max_size": max_size_bytes}
        )


def normalize_text(text: str) -> str:
    """
    Normalize text for processing
    
    Args:
        text: Raw text to normalize
        
    Returns:
        Normalized text
    """
    # Basic text normalization
    text = text.strip()
    text = ' '.join(text.split())  # Normalize whitespace
    return text


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    separator: str = "\n\n"
) -> List[str]:
    """
    Split text into overlapping chunks
    
    Args:
        text: Text to chunk
        chunk_size: Maximum size of each chunk
        chunk_overlap: Number of characters to overlap between chunks
        separator: Primary separator for splitting
        
    Returns:
        List of text chunks
    """
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    # Try to split on separator first
    paragraphs = text.split(separator)
    current_chunk = ""
    
    for paragraph in paragraphs:
        if len(current_chunk) + len(paragraph) <= chunk_size:
            current_chunk += (separator if current_chunk else "") + paragraph
        else:
            if current_chunk:
                chunks.append(current_chunk)
                # Start new chunk with overlap
                overlap_text = current_chunk[-chunk_overlap:] if len(current_chunk) > chunk_overlap else current_chunk
                current_chunk = overlap_text + separator + paragraph
            else:
                # Paragraph is longer than chunk_size, split it
                words = paragraph.split()
                current_chunk = ""
                for word in words:
                    if len(current_chunk) + len(word) + 1 <= chunk_size:
                        current_chunk += (" " if current_chunk else "") + word
                    else:
                        if current_chunk:
                            chunks.append(current_chunk)
                            current_chunk = word
                        else:
                            # Word is longer than chunk_size, split it
                            chunks.append(word[:chunk_size])
                            current_chunk = word[chunk_size:]
    
    if current_chunk:
        chunks.append(current_chunk)
    
    return [chunk for chunk in chunks if chunk.strip()]


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to make it filesystem-safe
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    import re
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\|?*]', '_', filename)
    # Remove leading/trailing dots and spaces
    filename = filename.strip('. ')
    # Limit length
    name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
    if len(name) > 200:
        name = name[:200]
    return f"{name}.{ext}" if ext else name


async def save_uploaded_file(file_content: bytes, filename: str, upload_dir: Path) -> Path:
    """
    Save uploaded file to disk
    
    Args:
        file_content: File content bytes
        filename: Original filename
        upload_dir: Directory to save file
        
    Returns:
        Path to saved file
    """
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename to avoid conflicts
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    file_hash = get_file_hash(file_content)[:8]
    safe_filename = sanitize_filename(filename)
    
    name, ext = safe_filename.rsplit('.', 1) if '.' in safe_filename else (safe_filename, '')
    unique_filename = f"{timestamp}_{file_hash}_{name}.{ext}" if ext else f"{timestamp}_{file_hash}_{name}"
    
    file_path = upload_dir / unique_filename
    
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(file_content)
    
    return file_path


def resize_image(image_path: Path, max_size: tuple = (1024, 1024)) -> Path:
    """
    Resize image if it exceeds maximum dimensions
    
    Args:
        image_path: Path to image file
        max_size: Maximum (width, height) dimensions
        
    Returns:
        Path to resized image (or original if no resize needed)
    """
    try:
        with Image.open(image_path) as img:
            if img.size[0] <= max_size[0] and img.size[1] <= max_size[1]:
                return image_path
            
            # Calculate new size maintaining aspect ratio
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Save resized image
            resized_path = image_path.with_stem(f"{image_path.stem}_resized")
            img.save(resized_path, optimize=True, quality=85)
            
            return resized_path
    except Exception:
        # Return original path if resize fails
        return image_path


def retry_async(max_retries: int = 3, delay: float = 1.0, exponential_backoff: bool = True):
    """
    Decorator for retrying async functions with exponential backoff
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        exponential_backoff: Whether to use exponential backoff
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt == max_retries:
                        break
                    
                    await asyncio.sleep(current_delay)
                    if exponential_backoff:
                        current_delay *= 2
            
            raise last_exception
        
        return wrapper
    return decorator


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format
    
    Args:
        size_bytes: File size in bytes
        
    Returns:
        Formatted size string (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def extract_text_from_image_metadata(image_path: Path) -> Optional[str]:
    """
    Extract text from image metadata (EXIF, etc.)
    
    Args:
        image_path: Path to image file
        
    Returns:
        Extracted text or None
    """
    try:
        with Image.open(image_path) as img:
            # Extract EXIF data
            exif_data = img._getexif() if hasattr(img, '_getexif') else None
            if exif_data:
                # Common EXIF tags that might contain text
                text_tags = [
                    270,  # ImageDescription
                    271,  # Make
                    272,  # Model
                    305,  # Software
                    306,  # DateTime
                ]
                
                text_parts = []
                for tag in text_tags:
                    if tag in exif_data and isinstance(exif_data[tag], str):
                        text_parts.append(exif_data[tag])
                
                return ' '.join(text_parts) if text_parts else None
    except Exception:
        pass
    
    return None

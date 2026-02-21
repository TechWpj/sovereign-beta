from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Union


class DocumentParser:
    """
    Parses various document formats into plain text.
    """

    SUPPORTED_EXTENSIONS = {
        '.txt', '.md', '.py', '.js', '.ts', '.java', '.c', '.cpp', '.h',
        '.html', '.css', '.json', '.yaml', '.yml', '.xml', '.csv',
        '.pdf', '.docx', '.doc', '.rst', '.tex'
    }

    def __init__(self):
        self.logger = logging.getLogger("DocumentParser")

    def parse(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Parse a document into text.

        Returns:
            Dictionary with 'text', 'metadata', 'success'
        """
        file_path = Path(file_path)

        if not file_path.exists():
            return {"success": False, "error": "File not found", "text": ""}

        ext = file_path.suffix.lower()

        try:
            if ext == '.pdf':
                return self._parse_pdf(file_path)
            elif ext == '.docx':
                return self._parse_docx(file_path)
            elif ext in {'.txt', '.md', '.rst', '.tex'}:
                return self._parse_text(file_path)
            elif ext in {'.py', '.js', '.ts', '.java', '.c', '.cpp', '.h', '.css', '.html'}:
                return self._parse_code(file_path)
            elif ext in {'.json', '.yaml', '.yml', '.xml'}:
                return self._parse_structured(file_path)
            elif ext == '.csv':
                return self._parse_csv(file_path)
            else:
                # Try as text
                return self._parse_text(file_path)

        except Exception as e:
            self.logger.error(f"Failed to parse {file_path}: {e}")
            return {"success": False, "error": str(e), "text": ""}

    def _parse_text(self, file_path: Path) -> Dict[str, Any]:
        """Parse plain text file."""
        text = file_path.read_text(encoding='utf-8', errors='replace')
        return {
            "success": True,
            "text": text,
            "metadata": {
                "filename": file_path.name,
                "extension": file_path.suffix,
                "size": file_path.stat().st_size,
                "type": "text"
            }
        }

    def _parse_code(self, file_path: Path) -> Dict[str, Any]:
        """Parse code file with language detection."""
        text = file_path.read_text(encoding='utf-8', errors='replace')

        # Detect language from extension
        lang_map = {
            '.py': 'python', '.js': 'javascript', '.ts': 'typescript',
            '.java': 'java', '.c': 'c', '.cpp': 'cpp', '.h': 'c',
            '.css': 'css', '.html': 'html'
        }

        return {
            "success": True,
            "text": text,
            "metadata": {
                "filename": file_path.name,
                "extension": file_path.suffix,
                "language": lang_map.get(file_path.suffix.lower(), 'unknown'),
                "size": file_path.stat().st_size,
                "type": "code",
                "line_count": text.count('\n') + 1
            }
        }

    def _parse_structured(self, file_path: Path) -> Dict[str, Any]:
        """Parse JSON/YAML/XML."""
        text = file_path.read_text(encoding='utf-8', errors='replace')

        return {
            "success": True,
            "text": text,
            "metadata": {
                "filename": file_path.name,
                "extension": file_path.suffix,
                "type": "structured",
                "size": file_path.stat().st_size
            }
        }

    def _parse_csv(self, file_path: Path) -> Dict[str, Any]:
        """Parse CSV file."""
        text = file_path.read_text(encoding='utf-8', errors='replace')
        lines = text.strip().split('\n')

        return {
            "success": True,
            "text": text,
            "metadata": {
                "filename": file_path.name,
                "type": "csv",
                "row_count": len(lines),
                "size": file_path.stat().st_size
            }
        }

    def _parse_pdf(self, file_path: Path) -> Dict[str, Any]:
        """Parse PDF file."""
        try:
            # Try PyPDF2 first
            try:
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text_parts = []
                    for page in reader.pages:
                        text_parts.append(page.extract_text() or '')
                    text = '\n\n'.join(text_parts)

                return {
                    "success": True,
                    "text": text,
                    "metadata": {
                        "filename": file_path.name,
                        "type": "pdf",
                        "page_count": len(reader.pages),
                        "size": file_path.stat().st_size
                    }
                }
            except ImportError:
                pass

            # Try pdfplumber
            try:
                import pdfplumber
                with pdfplumber.open(file_path) as pdf:
                    text_parts = []
                    for page in pdf.pages:
                        text_parts.append(page.extract_text() or '')
                    text = '\n\n'.join(text_parts)

                return {
                    "success": True,
                    "text": text,
                    "metadata": {
                        "filename": file_path.name,
                        "type": "pdf",
                        "page_count": len(pdf.pages),
                        "size": file_path.stat().st_size
                    }
                }
            except ImportError:
                pass

            return {
                "success": False,
                "error": "No PDF parser available. Install: pip install PyPDF2 or pdfplumber",
                "text": ""
            }

        except Exception as e:
            return {"success": False, "error": str(e), "text": ""}

    def _parse_docx(self, file_path: Path) -> Dict[str, Any]:
        """Parse DOCX file."""
        try:
            try:
                from docx import Document
                doc = Document(file_path)
                text_parts = [para.text for para in doc.paragraphs]
                text = '\n\n'.join(text_parts)

                return {
                    "success": True,
                    "text": text,
                    "metadata": {
                        "filename": file_path.name,
                        "type": "docx",
                        "paragraph_count": len(doc.paragraphs),
                        "size": file_path.stat().st_size
                    }
                }
            except ImportError:
                return {
                    "success": False,
                    "error": "python-docx not available. Install: pip install python-docx",
                    "text": ""
                }
        except Exception as e:
            return {"success": False, "error": str(e), "text": ""}

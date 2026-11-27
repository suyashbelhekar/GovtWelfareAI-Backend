# -*- coding: utf-8 -*-
"""
Text cleaner module:
Cleans extracted PDF text and tabular content while preserving Marathi Devanagari script,
numerals, currency figures, and structural clarity.
"""
import re
import unicodedata

def clean_text(text: str) -> str:
    """
    Standardizes whitespace, normalizes Unicode characters, removes control characters,
    and formats text into clean paragraphs.
    """
    if not text:
        return ""

    # Unicode normalization (NFKC ensures decomposed Devanagari characters are unified)
    text = unicodedata.normalize("NFKC", text)

    # Remove null bytes and non-printable control characters except newline and tab
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)

    # Replace non-breaking spaces with standard space
    text = text.replace('\xa0', ' ')

    # Replace multiple spaces/tabs with single space (while keeping newlines)
    lines = []
    for line in text.split('\n'):
        cleaned_line = re.sub(r'[ \t]+', ' ', line).strip()
        if cleaned_line:
            lines.append(cleaned_line)

    # Rejoin lines into clean paragraph flow
    # If a line doesn't end with sentence-ending punctuation or colon/dash, join with next
    result = []
    buffer = ""
    for line in lines:
        if not buffer:
            buffer = line
        else:
            # Check if previous line ended a complete sentence or list item
            if buffer.endswith(('.', ':', ';', '!', '?', '|', '।')) or line.startswith(('-', '*', '•', '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '१०', '१', '२', '३')):
                result.append(buffer)
                buffer = line
            else:
                buffer += " " + line
    if buffer:
        result.append(buffer)

    return "\n".join(result).strip()

def is_meaningful_text(text: str, min_chars: int = 30) -> bool:
    """
    Determines if an extracted text segment contains sufficient linguistic content,
    or if it is likely blank/scanned/noise.
    """
    if not text:
        return False
    # Count alphanumeric and Devanagari characters
    alphanumeric_count = len(re.findall(r'[\w\u0900-\u097F]', text))
    return alphanumeric_count >= min_chars

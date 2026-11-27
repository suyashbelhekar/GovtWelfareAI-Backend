# -*- coding: utf-8 -*-
"""
Chunker module:
Performs semantic and domain-aware chunking for government guidelines and structured records.
Preserves metadata and ensures eligibility conditions and list items remain intact.
"""
import re
from typing import List, Dict, Any
import config

class DocumentChunker:
    def __init__(self, chunk_size: int = config.CHUNK_SIZE, chunk_overlap: int = config.CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_all(self, pdf_records: List[Dict[str, Any]], structured_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Processes both PDF page records and structured records into standard searchable chunks.
        """
        all_chunks: List[Dict[str, Any]] = []

        # 1. Process structured records (Already semantically atomic, keep unified or lightly split)
        print(f"[DocumentChunker] Processing {len(structured_records)} structured dataset records...")
        for idx, rec in enumerate(structured_records):
            chunks = self._chunk_structured_record(rec, idx)
            all_chunks.extend(chunks)

        # 2. Process PDF pages
        print(f"[DocumentChunker] Processing {len(pdf_records)} PDF page records...")
        for idx, rec in enumerate(pdf_records):
            chunks = self._chunk_pdf_record(rec, idx)
            all_chunks.extend(chunks)

        print(f"[DocumentChunker] Total generated chunks: {len(all_chunks)}")
        return all_chunks

    def _chunk_structured_record(self, record: Dict[str, Any], record_idx: int) -> List[Dict[str, Any]]:
        """
        Converts structured records into chunks. If length exceeds chunk_size, splits on paragraphs.
        """
        text = record["text"].strip()
        chunks = []

        # If text is small to medium (<= chunk_size * 1.5), keep as single atomic chunk
        if len(text) <= self.chunk_size * 1.5:
            chunk_id = f"struct_{record['scheme_id']}_{record['document_name'].replace('.xlsx', '')}_{record_idx}"
            chunks.append({
                "chunk_id": chunk_id,
                "text": text,
                "scheme_id": record.get("scheme_id", "UNKNOWN"),
                "scheme_name": record.get("scheme_name", "UNKNOWN"),
                "document_name": record.get("document_name", "Structured Dataset"),
                "document_type": record.get("document_type", "Structured Data"),
                "source_url": record.get("source_url", ""),
                "page_number": record.get("page_number", 1),
                "government_level": record.get("government_level", "State"),
                "category": record.get("category", "General"),
                "source_type": "Structured_Dataset",
                "language": "mr/en"
            })
        else:
            # Split by double newline or bullet points
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            current_chunk = ""
            sub_idx = 0
            for p in paragraphs:
                if len(current_chunk) + len(p) <= self.chunk_size:
                    current_chunk += ("\n\n" + p if current_chunk else p)
                else:
                    if current_chunk:
                        chunk_id = f"struct_{record['scheme_id']}_{record['document_name'].replace('.xlsx', '')}_{record_idx}_{sub_idx}"
                        chunks.append({
                            "chunk_id": chunk_id,
                            "text": current_chunk,
                            "scheme_id": record.get("scheme_id", "UNKNOWN"),
                            "scheme_name": record.get("scheme_name", "UNKNOWN"),
                            "document_name": record.get("document_name", "Structured Dataset"),
                            "document_type": record.get("document_type", "Structured Data"),
                            "source_url": record.get("source_url", ""),
                            "page_number": record.get("page_number", 1),
                            "government_level": record.get("government_level", "State"),
                            "category": record.get("category", "General"),
                            "source_type": "Structured_Dataset",
                            "language": "mr/en"
                        })
                        sub_idx += 1
                    current_chunk = p
            if current_chunk:
                chunk_id = f"struct_{record['scheme_id']}_{record['document_name'].replace('.xlsx', '')}_{record_idx}_{sub_idx}"
                chunks.append({
                    "chunk_id": chunk_id,
                    "text": current_chunk,
                    "scheme_id": record.get("scheme_id", "UNKNOWN"),
                    "scheme_name": record.get("scheme_name", "UNKNOWN"),
                    "document_name": record.get("document_name", "Structured Dataset"),
                    "document_type": record.get("document_type", "Structured Data"),
                    "source_url": record.get("source_url", ""),
                    "page_number": record.get("page_number", 1),
                    "government_level": record.get("government_level", "State"),
                    "category": record.get("category", "General"),
                    "source_type": "Structured_Dataset",
                    "language": "mr/en"
                })

        return chunks

    def _chunk_pdf_record(self, record: Dict[str, Any], record_idx: int) -> List[Dict[str, Any]]:
        """
        Splits PDF page text into sensible semantic chunks without splitting eligibility criteria mid-sentence.
        """
        text = record["text"].strip()
        chunks = []

        if len(text) <= self.chunk_size:
            chunk_id = f"pdf_{record['scheme_id']}_{record['page_number']}_{record_idx}_0"
            chunks.append({
                "chunk_id": chunk_id,
                "text": text,
                "scheme_id": record.get("scheme_id", "UNKNOWN"),
                "scheme_name": record.get("scheme_name", "UNKNOWN"),
                "document_name": record.get("document_name", "Official PDF"),
                "document_type": record.get("document_type", "Official PDF"),
                "source_url": record.get("source_url", ""),
                "page_number": record.get("page_number", 1),
                "government_level": "State",
                "category": record.get("category", "General"),
                "source_type": "Official_PDF",
                "language": record.get("language", "mr/en")
            })
            return chunks

        # Split on sentence boundaries and bullet points
        # Handles English full stops and Devanagari danda '।'
        sentences = re.split(r'(?<=[.!?|।\n])\s+', text)
        
        current_chunk = ""
        sub_idx = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            if len(current_chunk) + len(sentence) <= self.chunk_size:
                current_chunk += (" " + sentence if current_chunk else sentence)
            else:
                if current_chunk:
                    chunk_id = f"pdf_{record['scheme_id']}_p{record['page_number']}_{record_idx}_{sub_idx}"
                    chunks.append({
                        "chunk_id": chunk_id,
                        "text": current_chunk,
                        "scheme_id": record.get("scheme_id", "UNKNOWN"),
                        "scheme_name": record.get("scheme_name", "UNKNOWN"),
                        "document_name": record.get("document_name", "Official PDF"),
                        "document_type": record.get("document_type", "Official PDF"),
                        "source_url": record.get("source_url", ""),
                        "page_number": record.get("page_number", 1),
                        "government_level": "State",
                        "category": record.get("category", "General"),
                        "source_type": "Official_PDF",
                        "language": record.get("language", "mr/en")
                    })
                    sub_idx += 1

                    # Keep overlap from end of current_chunk
                    overlap_words = current_chunk.split()[-15:]
                    current_chunk = " ".join(overlap_words) + " " + sentence
                else:
                    current_chunk = sentence

        if current_chunk:
            chunk_id = f"pdf_{record['scheme_id']}_p{record['page_number']}_{record_idx}_{sub_idx}"
            chunks.append({
                "chunk_id": chunk_id,
                "text": current_chunk,
                "scheme_id": record.get("scheme_id", "UNKNOWN"),
                "scheme_name": record.get("scheme_name", "UNKNOWN"),
                "document_name": record.get("document_name", "Official PDF"),
                "document_type": record.get("document_type", "Official PDF"),
                "source_url": record.get("source_url", ""),
                "page_number": record.get("page_number", 1),
                "government_level": "State",
                "category": record.get("category", "General"),
                "source_type": "Official_PDF",
                "language": record.get("language", "mr/en")
            })

        return chunks

# -*- coding: utf-8 -*-
"""
Ingest module:
Executes the full data ingestion pipeline:
1. Loads official PDFs page by page via PyMuPDF
2. Loads structured datasets from Excel and JSON records
3. Performs semantic chunking while preserving metadata
4. Generates multilingual embeddings via SentenceTransformers
5. Ingests all chunks into ChromaDB with deduplication and rebuild support
"""
import argparse
import time
from pathlib import Path

import config
from document_loader import DocumentLoader
from chunker import DocumentChunker
from vector_store import VectorStore

def run_ingestion(rebuild: bool = False):
    print("=" * 80)
    print(" GOVERNMENT SCHEME ELIGIBILITY ASSISTANT — RAG INGESTION PIPELINE")
    print("=" * 80)
    start_time = time.time()

    vector_store = VectorStore()
    if rebuild:
        print("[Ingest] Rebuild flag specified. Cleaning existing vector store...")
        vector_store.rebuild_database()

    # 1. Load documents
    loader = DocumentLoader()
    pdf_records, structured_records = loader.load_all_sources()

    # 2. Chunk documents
    chunker = DocumentChunker(chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP)
    all_chunks = chunker.chunk_all(pdf_records=pdf_records, structured_records=structured_records)

    # 3. Store in ChromaDB
    print(f"\n[Ingest] Ingesting {len(all_chunks)} chunks into ChromaDB...")
    added_count = vector_store.add_chunks(all_chunks, batch_size=64)

    elapsed = time.time() - start_time
    print("\n" + "=" * 80)
    print(" INGESTION PIPELINE SUMMARY")
    print("=" * 80)
    print(f"Total Source PDFs Processed: {loader.loaded_documents_count}")
    print(f"Total PDF Page Records: {len(pdf_records)}")
    print(f"Total Structured Records: {len(structured_records)}")
    print(f"Total Clean Chunks Generated: {len(all_chunks)}")
    print(f"Total Chunks Upserted to ChromaDB: {added_count}")
    print(f"Current ChromaDB Collection Size: {vector_store.count()}")
    print(f"Vector Database Location: {config.CHROMA_DIR.resolve()}")
    print(f"Total Time Taken: {elapsed:.2f} seconds")
    print("=" * 80)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest government scheme documents into ChromaDB.")
    parser.add_argument("--rebuild", "-r", action="store_true", help="Rebuild the vector database from scratch.")
    args = parser.parse_args()

    run_ingestion(rebuild=args.rebuild)

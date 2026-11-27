# -*- coding: utf-8 -*-
"""
Document loader module:
Loads official government PDFs page by page using PyMuPDF,
loads structured data from Excel workbooks and JSON records,
and produces standardized document objects with comprehensive metadata.
"""
import os
import json
from pathlib import Path
from typing import List, Dict, Any, Tuple
import pymupdf as fitz
import openpyxl

import config
from text_cleaner import clean_text, is_meaningful_text

class DocumentLoader:
    def __init__(self):
        self.scanned_or_empty_pages: List[Dict[str, Any]] = []
        self.loaded_documents_count = 0
        self.loaded_structured_records = 0

    def load_all_sources(self) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Loads both PDF documents and structured knowledge base (Excel & JSON).
        Returns (pdf_page_records, structured_records).
        """
        print("[DocumentLoader] Starting knowledge base loading...")
        pdf_records = self.load_pdf_documents()
        structured_records = self.load_structured_datasets()
        
        print(f"[DocumentLoader] Loading complete.")
        print(f" - Valid PDF Page Records: {len(pdf_records)}")
        print(f" - Structured Dataset Records: {len(structured_records)}")
        print(f" - Detected Low-Text / Scanned Pages: {len(self.scanned_or_empty_pages)}")
        
        return pdf_records, structured_records

    def load_pdf_documents(self) -> List[Dict[str, Any]]:
        """
        Walks Official_Documents directory, parses every PDF page by page with PyMuPDF.
        """
        pdf_pages = []
        if not config.OFFICIAL_DOCS_DIR.exists():
            print(f"[DocumentLoader] Warning: Directory {config.OFFICIAL_DOCS_DIR} does not exist.")
            return pdf_pages

        scheme_folders = sorted([f for f in config.OFFICIAL_DOCS_DIR.iterdir() if f.is_dir()])
        
        for folder in scheme_folders:
            folder_name = folder.name
            # Extract scheme ID from folder prefix (e.g. S001_...)
            scheme_id = folder_name.split("_")[0] if "_" in folder_name else "UNKNOWN"
            scheme_name = folder_name.replace(f"{scheme_id}_", "").replace("_", " ")

            pdf_files = sorted(folder.glob("*.pdf"))
            for pdf_file in pdf_files:
                doc_name = pdf_file.name
                try:
                    doc = fitz.open(pdf_file)
                    total_pages = len(doc)
                    
                    for page_num in range(total_pages):
                        page = doc[page_num]
                        raw_text = page.get_text("text")
                        cleaned = clean_text(raw_text)
                        
                        if is_meaningful_text(cleaned, min_chars=35):
                            pdf_pages.append({
                                "text": cleaned,
                                "source_type": "PDF",
                                "scheme_id": scheme_id,
                                "scheme_name": scheme_name,
                                "document_name": doc_name,
                                "document_type": "Official PDF / Government Resolution / Guidelines",
                                "page_number": page_num + 1,
                                "total_pages": total_pages,
                                "file_path": str(pdf_file),
                                "language": "mr/en"
                            })
                        else:
                            self.scanned_or_empty_pages.append({
                                "scheme_id": scheme_id,
                                "scheme_name": scheme_name,
                                "document_name": doc_name,
                                "page_number": page_num + 1,
                                "char_count": len(cleaned.strip()),
                                "sample_text": cleaned[:50]
                            })
                    doc.close()
                    self.loaded_documents_count += 1
                except Exception as e:
                    print(f"[DocumentLoader] Error reading PDF {pdf_file}: {e}")

        return pdf_pages

    def load_structured_datasets(self) -> List[Dict[str, Any]]:
        """
        Loads records from Excel workbooks in Structured_Datasets.
        Each record is converted into a rich textual representation with metadata.
        """
        records = []
        if not config.STRUCTURED_DIR.exists():
            return records

        # 1. Scheme Master
        master_file = config.STRUCTURED_DIR / "Scheme_Master.xlsx"
        if master_file.exists():
            wb = openpyxl.load_workbook(master_file, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                if data.get("Scheme_ID"):
                    text = (
                        f"Scheme ID: {data.get('Scheme_ID')}\n"
                        f"Official Name (English): {data.get('Scheme_Name_EN')}\n"
                        f"शासकीय नाव (मराठी): {data.get('Scheme_Name_MR')}\n"
                        f"Department (विभाग): {data.get('Department_EN')} | {data.get('Department_MR')}\n"
                        f"Level: {data.get('Level')}\n"
                        f"Category: {data.get('Category')}\n"
                        f"Description (English): {data.get('Brief_Description_EN')}\n"
                        f"तपशील (मराठी): {data.get('Brief_Description_MR')}\n"
                        f"Target Beneficiaries (English): {data.get('Target_Beneficiaries_EN')}\n"
                        f"पात्र लाभार्थी (मराठी): {data.get('Target_Beneficiaries_MR')}\n"
                        f"Status: {data.get('Status')}\n"
                        f"Official Portal: {data.get('Official_Portal_URL')}"
                    )
                    records.append({
                        "text": text,
                        "source_type": "Structured_Dataset",
                        "scheme_id": data.get("Scheme_ID"),
                        "scheme_name": data.get("Scheme_Name_EN"),
                        "document_name": "Scheme_Master.xlsx",
                        "document_type": "Scheme Master Registry",
                        "page_number": 1,
                        "government_level": data.get("Level", "State"),
                        "category": data.get("Category"),
                        "source_url": data.get("Official_Portal_URL", "")
                    })

        # 2. Eligibility Rules
        rules_file = config.STRUCTURED_DIR / "Eligibility_Rules.xlsx"
        if rules_file.exists():
            wb = openpyxl.load_workbook(rules_file, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                if data.get("Scheme_ID"):
                    text = (
                        f"Scheme ID: {data.get('Scheme_ID')} - {data.get('Scheme_Name')}\n"
                        f"Eligibility Rule ID: {data.get('Rule_ID')}\n"
                        f"Condition Type: {data.get('Condition_Type')} ({data.get('Field_Name')})\n"
                        f"Parameter Rule: {data.get('Operator')} {data.get('Condition_Value_EN')}\n"
                        f"मराठी निकष: {data.get('Condition_Value_MR')}\n"
                        f"Mandatory: {data.get('Is_Mandatory')} | Is Exclusion Rule: {data.get('Is_Exclusion_Rule')}\n"
                        f"Eligibility Detail (EN): {data.get('Rule_Description_EN')}\n"
                        f"पात्रता तपशील (मराठी): {data.get('Rule_Description_MR')}\n"
                        f"Source Evidence: {data.get('Source_Document')} ({data.get('Source_Page_Reference')})"
                    )
                    records.append({
                        "text": text,
                        "source_type": "Structured_Dataset",
                        "scheme_id": data.get("Scheme_ID"),
                        "scheme_name": data.get("Scheme_Name"),
                        "document_name": "Eligibility_Rules.xlsx",
                        "document_type": "Eligibility Criteria Rules",
                        "page_number": 1,
                        "condition_type": data.get("Condition_Type"),
                        "source_reference": f"{data.get('Source_Document')} {data.get('Source_Page_Reference')}"
                    })

        # 3. Benefits Data
        benefits_file = config.STRUCTURED_DIR / "Benefits_Data.xlsx"
        if benefits_file.exists():
            wb = openpyxl.load_workbook(benefits_file, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                if data.get("Scheme_ID"):
                    text = (
                        f"Scheme ID: {data.get('Scheme_ID')} - {data.get('Scheme_Name')}\n"
                        f"Benefit ID: {data.get('Benefit_ID')}\n"
                        f"Benefit Type: {data.get('Benefit_Type')}\n"
                        f"Amount / Quantum: {data.get('Amount_Value')} {data.get('Currency')}\n"
                        f"Frequency: {data.get('Frequency')} | Duration: {data.get('Duration')}\n"
                        f"Benefit Description (EN): {data.get('Benefit_Description_EN')}\n"
                        f"लाभ स्वरूप (मराठी): {data.get('Benefit_Description_MR')}\n"
                        f"Conditions (EN): {data.get('Conditions_EN')}\n"
                        f"अटी व शर्ती (मराठी): {data.get('Conditions_MR')}\n"
                        f"Maximum Limit: {data.get('Maximum_Limit')}\n"
                        f"Source Evidence: {data.get('Source_Document')} ({data.get('Source_Page_Reference')})"
                    )
                    records.append({
                        "text": text,
                        "source_type": "Structured_Dataset",
                        "scheme_id": data.get("Scheme_ID"),
                        "scheme_name": data.get("Scheme_Name"),
                        "document_name": "Benefits_Data.xlsx",
                        "document_type": "Financial & In-Kind Benefits",
                        "page_number": 1,
                        "source_reference": f"{data.get('Source_Document')} {data.get('Source_Page_Reference')}"
                    })

        # 4. Document Checklist
        doc_file = config.STRUCTURED_DIR / "Document_Checklist.xlsx"
        if doc_file.exists():
            wb = openpyxl.load_workbook(doc_file, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                if data.get("Scheme_ID"):
                    text = (
                        f"Scheme ID: {data.get('Scheme_ID')} - {data.get('Scheme_Name')}\n"
                        f"Document ID: {data.get('Doc_Checklist_ID')}\n"
                        f"Required Document (EN): {data.get('Document_Name_EN')}\n"
                        f"आवश्यक कागदपत्र (मराठी): {data.get('Document_Name_MR')}\n"
                        f"Mandatory Status: {data.get('Is_Mandatory')}\n"
                        f"Conditions When Required (EN): {data.get('Condition_Under_Which_Required_EN')}\n"
                        f"लागू असण्याची स्थिती (मराठी): {data.get('Condition_Under_Which_Required_MR')}\n"
                        f"Issuing Authority (EN): {data.get('Issuing_Authority_EN')}\n"
                        f"देणारे प्राधिकरण (मराठी): {data.get('Issuing_Authority_MR')}\n"
                        f"Notes: {data.get('Document_Description_Notes')}"
                    )
                    records.append({
                        "text": text,
                        "source_type": "Structured_Dataset",
                        "scheme_id": data.get("Scheme_ID"),
                        "scheme_name": data.get("Scheme_Name"),
                        "document_name": "Document_Checklist.xlsx",
                        "document_type": "Document Checklist",
                        "page_number": 1
                    })

        # 5. Application Guidelines
        app_file = config.STRUCTURED_DIR / "Application_Guidelines.xlsx"
        if app_file.exists():
            wb = openpyxl.load_workbook(app_file, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                if data.get("Scheme_ID"):
                    text = (
                        f"Scheme ID: {data.get('Scheme_ID')} - {data.get('Scheme_Name')}\n"
                        f"Application Mode: {data.get('Application_Mode')}\n"
                        f"Portal Name: {data.get('Application_Portal_Name')}\n"
                        f"Portal URL: {data.get('Application_Portal_URL')}\n"
                        f"Application Steps (English):\n{data.get('Application_Steps_EN')}\n"
                        f"अर्ज प्रक्रिया (मराठी):\n{data.get('Application_Steps_MR')}\n"
                        f"Required Forms: {data.get('Required_Forms')}\n"
                        f"Application Fee: {data.get('Application_Fee')}\n"
                        f"Application Deadline: {data.get('Application_Deadline')}\n"
                        f"Renewal Policy (EN): {data.get('Renewal_Process_EN')}\n"
                        f"नूतनीकरण पद्धत (मराठी): {data.get('Renewal_Process_MR')}\n"
                        f"Responsible Authority: {data.get('Responsible_Officer_Department')}"
                    )
                    records.append({
                        "text": text,
                        "source_type": "Structured_Dataset",
                        "scheme_id": data.get("Scheme_ID"),
                        "scheme_name": data.get("Scheme_Name"),
                        "document_name": "Application_Guidelines.xlsx",
                        "document_type": "Application Procedure Guidelines",
                        "page_number": 1,
                        "source_url": data.get("Application_Portal_URL", "")
                    })

        # 6. Scheme FAQs
        faq_file = config.STRUCTURED_DIR / "Scheme_FAQ.xlsx"
        if faq_file.exists():
            wb = openpyxl.load_workbook(faq_file, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                if data.get("Scheme_ID"):
                    text = (
                        f"Scheme ID: {data.get('Scheme_ID')} - {data.get('Scheme_Name')}\n"
                        f"FAQ ID: {data.get('FAQ_ID')} | Category: {data.get('Topic_Category')}\n"
                        f"Question (EN): {data.get('Question_EN')}\n"
                        f"प्रश्न (मराठी): {data.get('Question_MR')}\n"
                        f"Answer (EN): {data.get('Answer_EN')}\n"
                        f"उत्तर (मराठी): {data.get('Answer_MR')}\n"
                        f"Source Reference: {data.get('Source_Reference')}"
                    )
                    records.append({
                        "text": text,
                        "source_type": "Structured_Dataset",
                        "scheme_id": data.get("Scheme_ID"),
                        "scheme_name": data.get("Scheme_Name"),
                        "document_name": "Scheme_FAQ.xlsx",
                        "document_type": "Frequently Asked Questions",
                        "page_number": 1,
                        "topic_category": data.get("Topic_Category")
                    })

        self.loaded_structured_records = len(records)
        return records

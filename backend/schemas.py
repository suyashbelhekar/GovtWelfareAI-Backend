# -*- coding: utf-8 -*-
"""
Pydantic Schemas for FastAPI Government Scheme Eligibility Assistant Backend.
Defines strict validation for requests and responses.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# --- Request Models ---

class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message content")

class QuestionRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User question in English or Marathi regarding Maharashtra government schemes.",
        example="Who is eligible for Mukhyamantri Majhi Ladki Bahin Yojana?"
    )
    top_k: Optional[int] = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of relevant document chunks to retrieve."
    )
    scheme_id: Optional[str] = Field(
        default=None,
        description="Optional Scheme ID to restrict retrieval (e.g. S001, S009).",
        example="S009"
    )
    category: Optional[str] = Field(
        default=None,
        description="Optional Scheme Category to filter retrieval (e.g. Education, Agriculture, Women and Child Welfare).",
        example="Women and Child Welfare"
    )
    chat_history: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Recent conversation history for context-aware follow-up responses."
    )

# --- Response Models ---

class SourceCitation(BaseModel):
    scheme_id: Optional[str] = Field(default="", description="Identifier of the scheme (e.g. S001)")
    scheme_name: Optional[str] = Field(default="", description="Name of the scheme")
    document_name: str = Field(..., description="Name of official source document or dataset")
    page_number: Any = Field(default=1, description="Page number where evidence is found")
    similarity: float = Field(..., description="Relevance score (0.0 to 1.0)")

class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    similarity: float
    metadata: Dict[str, Any]

class AnswerResponse(BaseModel):
    question: str
    answer: str
    sources: List[SourceCitation]
    official_links: List[str]
    chunks_count: int
    evidence_found: bool
    intent: Optional[str] = Field(default=None, description="Query intent: 'casual', 'rag', or 'empty'")
    retrieved_chunks: Optional[List[RetrievedChunk]] = None

class SchemeSummary(BaseModel):
    scheme_id: str
    scheme_name_en: str
    scheme_name_mr: str
    department_en: str
    department_mr: str
    level: str
    category: str
    status: str
    official_portal_url: Optional[str] = ""
    brief_description_en: Optional[str] = ""
    brief_description_mr: Optional[str] = ""

class SchemesListResponse(BaseModel):
    total_schemes: int
    schemes: List[SchemeSummary]

class CategoryItem(BaseModel):
    category_name: str
    scheme_count: int
    schemes: List[str]

class CategoriesResponse(BaseModel):
    total_categories: int
    categories: List[CategoryItem]

class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    vector_db_status: str
    vector_count: int
    llm_model: str
    embedding_model: str
    total_schemes: int

# --- Profile & Eligibility Models ---

class ProfileRequest(BaseModel):
    age: Optional[int] = Field(default=None, description="Age in years (e.g. 28)")
    gender: Optional[str] = Field(default=None, description="Gender: Female, Male, Transgender, Other")
    caste_category: Optional[str] = Field(default=None, description="Caste Category: General, SC, ST, OBC, VJNT, SBC, EWS")
    annual_income: Optional[float] = Field(default=None, description="Annual Family Gross Income in INR")
    is_maharashtra_domicile: Optional[bool] = Field(default=True, description="Whether applicant holds Maharashtra domicile/resident proof")
    residence_years: Optional[int] = Field(default=15, description="Years residing continuously in Maharashtra")
    occupation: Optional[str] = Field(default=None, description="Farmer, Student, Senior Citizen, Unemployed, Salaried, Self-employed, Other")
    is_farmer: Optional[bool] = Field(default=False, description="Whether applicant owns agricultural land or is registered farmer")
    land_area_hectares: Optional[float] = Field(default=0.0, description="Agricultural land ownership in hectares")
    is_student: Optional[bool] = Field(default=False, description="Whether currently enrolled in school or higher education")
    is_hostel_resident: Optional[bool] = Field(default=False, description="Whether residing in approved college hostel")
    has_disability: Optional[bool] = Field(default=False, description="Whether applicant has certified disability")
    disability_percentage: Optional[float] = Field(default=0.0, description="Percentage of certified disability (e.g. 40%)")
    housing_status: Optional[str] = Field(default=None, description="Kutcha house, Houseless, Pucca house")
    ration_card: Optional[str] = Field(default=None, description="Yellow, Orange, White, None")
    marital_status: Optional[str] = Field(default=None, description="Married, Unmarried, Widow, Divorced, Destitute")
    has_lpg_connection: Optional[bool] = Field(default=False, description="Has registered domestic LPG connection under PMUY")

class SchemeEligibilityResult(BaseModel):
    scheme_id: str
    scheme_name_en: str
    scheme_name_mr: str
    category: str
    status: str  # "Likely Eligible", "Needs Verification", "Not Eligible"
    status_mr: str  # "पात्र (संभाव्य)", "पडताळणी आवश्यक", "अपात्र"
    match_score: float  # 0.0 to 1.0
    match_percentage: int = Field(default=0, description="Eligibility match percentage based on actual scheme conditions")
    matched_criteria: List[str]
    missing_or_failed_criteria: List[str]
    verification_needed: List[str]
    key_benefit_en: str
    key_benefit_mr: str
    official_portal_url: str
    benefits: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="Scheme benefits list")
    required_documents: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="Required documents checklist")

class EligibilityAnalysisResponse(BaseModel):
    total_evaluated: int
    eligible_count: int
    conditional_count: int
    ineligible_count: int
    eligible_schemes: List[SchemeEligibilityResult]
    conditional_schemes: List[SchemeEligibilityResult]
    ineligible_schemes: List[SchemeEligibilityResult]
    evaluation_summary_en: str
    evaluation_summary_mr: str

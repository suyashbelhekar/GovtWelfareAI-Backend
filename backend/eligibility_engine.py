# -*- coding: utf-8 -*-
"""
Eligibility Engine for Government Scheme Eligibility Assistant.
Performs deterministic, rule-based evaluation of user demographic profiles
against all 20 Maharashtra Government Welfare Schemes in the knowledge base.
"""
from typing import Dict, Any, List, Tuple, Optional
import json
from pathlib import Path
from schemas import ProfileRequest, SchemeEligibilityResult, EligibilityAnalysisResponse

DATASET_DIR = Path(__file__).parent.parent / "Government_Scheme_RAG_Dataset"
SCHEME_JSON_DIR = DATASET_DIR / "Scheme_Data_JSON"

_SCHEME_ASSETS_CACHE: Dict[str, Dict[str, Any]] = {}

def load_scheme_assets(scheme_id: str) -> Dict[str, Any]:
    """Loads required documents and benefits from official scheme JSON files."""
    if not _SCHEME_ASSETS_CACHE:
        if SCHEME_JSON_DIR.exists():
            for json_file in SCHEME_JSON_DIR.glob("S*.json"):
                try:
                    with open(json_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        sid = data.get("scheme_id")
                        docs = []
                        for d in data.get("document_checklist", []):
                            docs.append({
                                "document_name_en": d.get("Document_Name_EN", ""),
                                "document_name_mr": d.get("Document_Name_MR", ""),
                                "is_mandatory": str(d.get("Is_Mandatory", "")).strip().lower() in ["mandatory", "yes", "true", "आवश्यक", "अनिवार्य"],
                                "issuing_authority_en": d.get("Issuing_Authority_EN", ""),
                                "issuing_authority_mr": d.get("Issuing_Authority_MR", "")
                            })
                        bens = []
                        for b in data.get("benefits", []):
                            bens.append({
                                "benefit_type": b.get("Benefit_Type", "Grant"),
                                "benefit_description_en": b.get("Benefit_Description_EN", ""),
                                "benefit_description_mr": b.get("Benefit_Description_MR", ""),
                                "amount_value": str(b.get("Amount_Value", "")),
                                "frequency": str(b.get("Frequency", "")),
                                "maximum_limit": str(b.get("Maximum_Limit", ""))
                            })
                        _SCHEME_ASSETS_CACHE[sid] = {
                            "benefits": bens,
                            "required_documents": docs
                        }
                except Exception:
                    pass
    return _SCHEME_ASSETS_CACHE.get(scheme_id, {"benefits": [], "required_documents": []})

# Scheme Metadata and Key Benefits mapping
SCHEME_EVAL_METADATA = {
    "S001": {
        "name_en": "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna (EBC)",
        "name_mr": "राजर्षी छत्रपती शाहू महाराज शिक्षण शुल्क शिष्यवृत्ती योजना (ईबीसी)",
        "category": "Education",
        "benefit_en": "50% Tuition Fee & Exam Fee reimbursement for professional/higher education courses.",
        "benefit_mr": "उच्च व व्यावसायिक अभ्यासक्रमांसाठी ५०% शिक्षण शुल्क व परीक्षा शुल्क प्रतिपूर्ती.",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S002": {
        "name_en": "Dr. Punjabrao Deshmukh Vastigruh Nirvah Bhatta Yojna",
        "name_mr": "डॉ. पंजाबराव देशमुख वसतिगृह निर्वाह भत्ता योजना",
        "category": "Education",
        "benefit_en": "Hostel maintenance allowance up to Rs. 30,000 (Tier-1 cities) or Rs. 20,000 (other areas) per year.",
        "benefit_mr": "वसतिगृहात राहणाऱ्या विद्यार्थ्यांसाठी प्रतिवर्ष रु. २०,००० ते ३०,००० निर्वाह भत्ता.",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S003": {
        "name_en": "Post Matric Scholarship to VJNT, OBC and SBC Students",
        "name_mr": "विजाभज, इतर मागासप्रवर्ग व विमाप्र विद्यार्थ्यांसाठी मॅट्रिकोत्तर शिष्यवृत्ती",
        "category": "Education",
        "benefit_en": "100% Tuition & Exam fee waiver plus monthly maintenance allowance for post-matric studies.",
        "benefit_mr": "१००% शिक्षण व परीक्षा शुल्क माफी आणि दरमहा निर्वाह भत्ता.",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S004": {
        "name_en": "Savitribai Phule Scholarship for VJNT and SBC Girl Students",
        "name_mr": "क्रांतिज्योती सावित्रीबाई फुले शिष्यवृत्ती (विजाभज व विमाप्र मुलींसाठी)",
        "category": "Education",
        "benefit_en": "Annual scholarship of Rs. 600 (Class 5-7) and Rs. 1,000 (Class 8-10) with no income ceiling.",
        "benefit_mr": "इयत्ता ५ वी ते १० वी मधील विद्यार्थिनींना रु. ६०० ते १,००० वार्षिक शिष्यवृत्ती (उत्पन्नाची अट नाही).",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S005": {
        "name_en": "Namo Shetkari Maha Sanman Nidhi Yojana",
        "name_mr": "नमो शेतकरी महासन्मान निधी योजना",
        "category": "Agriculture",
        "benefit_en": "Rs. 6,000 per year direct income support (Rs. 2,000 every 4 months) supplementary to PM-KISAN.",
        "benefit_mr": "शेतकऱ्यांना दरवर्षी रु. ६,००० थेट आर्थिक मदत (३ हप्त्यांमध्ये).",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S006": {
        "name_en": "Magel Tyala Shet-Tale (Farm Pond on Demand)",
        "name_mr": "मागेल त्याला शेततळे योजना",
        "category": "Agriculture",
        "benefit_en": "Direct subsidy up to Rs. 50,000 to Rs. 75,000 for constructing a farm pond on agricultural land.",
        "benefit_mr": "शेततळे खोदकाम व प्लास्टिक अस्तरीकरणासाठी रु. ५०,००० ते ७५,००० पर्यंत थेट अनुदान.",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S007": {
        "name_en": "Gopinath Munde Shetkari Apghat Suraksha Sanugrah Anudan Yojana",
        "name_mr": "गोपीनाथ मुंडे शेतकरी अपघात सुरक्षा सानुग्रह अनुदान योजना",
        "category": "Agriculture",
        "benefit_en": "Financial ex-gratia grant of Rs. 2,00,000 in case of accidental death / double limb loss; Rs. 1,00,000 for single limb disability.",
        "benefit_mr": "अपघाती मृत्यू किंवा कायमचे अपंगत्व आल्यास रु. २,००,००० पर्यंत सानुग्रह अनुदान.",
        "portal": "https://krishi.maharashtra.gov.in"
    },
    "S008": {
        "name_en": "Dr. Babasaheb Ambedkar Krushi Swavalamban Yojana",
        "name_mr": "डॉ. बाबासाहेब आंबेडकर कृषी स्वावलंबन योजना",
        "category": "Agriculture",
        "benefit_en": "100% subsidy up to Rs. 2,50,000 for new wells, farm ponds, electric pump sets, and drip irrigation.",
        "benefit_mr": "नवीन विहीर (रु. २.५ लाख), शेततळे, पंप संच आणि ठिबक सिंचनासाठी १००% शासकीय अनुदान.",
        "portal": "https://mahadbt.maharashtra.gov.in"
    },
    "S009": {
        "name_en": "Mukhyamantri Majhi Ladki Bahin Yojana",
        "name_mr": "मुख्यमंत्री माझी लाडकी बहीण योजना",
        "category": "Women and Child Welfare",
        "benefit_en": "Direct monthly cash transfer of Rs. 1,500 (Rs. 18,000/year) directly into woman's Aadhaar-linked bank account.",
        "benefit_mr": "पात्र महिलांच्या आधार जोडणी असलेल्या बँक खात्यात दरमहा रु. १,५०० थेट जमा.",
        "portal": "https://ladakibahin.maharashtra.gov.in"
    },
    "S010": {
        "name_en": "Lek Ladki Yojana",
        "name_mr": "लेक लाडकी योजना",
        "category": "Women and Child Welfare",
        "benefit_en": "Cumulative financial grant of Rs. 1,01,000 released in 5 stages from birth till the girl turns 18 years old.",
        "benefit_mr": "मुलीच्या जन्मापासून ते १८ वर्षे वयापर्यंत ५ टप्प्यांत एकूण रु. १,०१,००० ची आर्थिक मदत.",
        "portal": "https://womenchild.maharashtra.gov.in"
    },
    "S011": {
        "name_en": "Kanya Van Samruddhi Yojana",
        "name_mr": "कन्या वन समृद्धी योजना",
        "category": "Women and Child Welfare",
        "benefit_en": "Free distribution of 10 high-value fruit and timber saplings to rural families upon the birth of a girl child.",
        "benefit_mr": "शेतकरी कुटुंबात मुलगी जन्माला आल्यास १० फळझाडे व वनझाडांची रोपे मोफत वाटप.",
        "portal": "https://mahaforest.gov.in"
    },
    "S012": {
        "name_en": "Mukhyamantri Annapurna Yojana",
        "name_mr": "मुख्यमंत्री अन्नपूर्णा योजना",
        "category": "Women and Child Welfare",
        "benefit_en": "3 free LPG domestic gas cylinder refills per financial year for Ladki Bahin and PM Ujjwala beneficiaries.",
        "benefit_mr": "दरवर्षी ३ घरगुती एलपीजी सिलिंडर मोफत (अनुदान थेट बँक खात्यात जमा).",
        "portal": "https://mahafood.gov.in"
    },
    "S013": {
        "name_en": "Sanjay Gandhi Niradhar Anudan Yojana",
        "name_mr": "संजय गांधी निराधार अनुदान योजना",
        "category": "Senior Citizens and Disability Welfare",
        "benefit_en": "Monthly pension of Rs. 1,500 (single beneficiary) or Rs. 2,000 (family with 2+ beneficiaries) for destitute and disabled.",
        "benefit_mr": "निराधार, अंध, अपंग आणि विधवा नागरिकांना दरमहा रु. १,५०० ते २,००० थेट पेन्शन.",
        "portal": "https://sjsa.maharashtra.gov.in"
    },
    "S014": {
        "name_en": "Shravanbal Seva Rajya Nivruttivetan Yojana",
        "name_mr": "श्रावणबाळ सेवा राज्य निवृत्तीवेतन योजना",
        "category": "Senior Citizens Welfare",
        "benefit_en": "Monthly pension of Rs. 1,500 for senior citizens aged 65 and above from economically weak families.",
        "benefit_mr": "६५ वर्षे व त्यावरील ज्येष्ठ नागरिकांना दरमहा रु. १,५०० राज्य निवृत्तीवेतन.",
        "portal": "https://sjsa.maharashtra.gov.in"
    },
    "S015": {
        "name_en": "Matoshri Vrudhashram Yojana",
        "name_mr": "मातोश्री वृद्धाश्रम योजना",
        "category": "Senior Citizens Welfare",
        "benefit_en": "Free residential accommodation, nutritious food, medical care, and clothing for destitute senior citizens (60+).",
        "benefit_mr": "६० वर्षांवरील निराधार वृद्धांसाठी मोफत निवास, भोजन, वस्त्र आणि आरोग्य सुविधा.",
        "portal": "https://sjsa.maharashtra.gov.in"
    },
    "S016": {
        "name_en": "Financial Assistance / Swadhar for Divyang Persons",
        "name_mr": "दिव्यांग व्यक्तींसाठी शिष्यवृत्ती व स्वाधार योजना",
        "category": "Disability Welfare & Education",
        "benefit_en": "Monthly scholarship of Rs. 1,000 to Rs. 2,000 plus reader allowance for disabled students in higher education.",
        "benefit_mr": "४०% पेक्षा जास्त दिव्यांगत्व असलेल्या विद्यार्थ्यांना उच्च शिक्षणासाठी दरमहा शिष्यवृत्ती व निर्वाह भत्ता.",
        "portal": "https://sjsa.maharashtra.gov.in"
    },
    "S017": {
        "name_en": "Ramai Awas Yojana (Gharkul)",
        "name_mr": "रमाई आवास योजना (घरकुल)",
        "category": "Housing and Social Welfare",
        "benefit_en": "Rs. 1,20,000 to Rs. 2,50,000 grant for constructing a permanent pucca house for SC and Neo-Buddhist families.",
        "benefit_mr": "अनुसूचित जाती व नवबौद्ध बेघर कुटुंबांना पक्के घर बांधण्यासाठी रु. १.२ ते २.५ लाख शासकीय अनुदान.",
        "portal": "https://sjsa.maharashtra.gov.in"
    },
    "S018": {
        "name_en": "Shabari Gharkul Yojana",
        "name_mr": "शबरी आदिवासी घरकुल योजना",
        "category": "Housing and Social Welfare",
        "benefit_en": "Rs. 1,20,000 to Rs. 2,50,000 grant for permanent housing for Scheduled Tribe (ST) families.",
        "benefit_mr": "अनुसूचित जमाती (ST) प्रवर्गातील बेघर कुटुंबांना पक्के घर बांधण्यासाठी संपूर्ण शासकीय अनुदान.",
        "portal": "https://tribal.maharashtra.gov.in"
    },
    "S019": {
        "name_en": "Yashwantrao Chavan Mukt Vasahat Yojana",
        "name_mr": "यशवंतराव चव्हाण मुक्त वसाहत योजना",
        "category": "Housing and Social Welfare",
        "benefit_en": "Free residential plot + Rs. 1,20,000 construction subsidy for Nomadic & De-notified Tribes (VJNT).",
        "benefit_mr": "विमुक्त जाती व भटक्या जमातींना (VJNT) मोफत निवासी भूखंड आणि घर बांधणीसाठी अनुदान.",
        "portal": "https://sjsa.maharashtra.gov.in"
    },
    "S020": {
        "name_en": "Punyashlok Ahilyadevi Holkar Gharkul Yojana",
        "name_mr": "पुण्यश्लोक अहिल्यादेवी होळकर घरकुल योजना",
        "category": "Housing and Social Welfare",
        "benefit_en": "Financial grant of Rs. 1,20,000 to Rs. 1,40,000 for houseless Dhangar (NT-C) community families.",
        "benefit_mr": "धनगर समाजातील (NT-C) बेघर व पारंपारिक मेंढपाळ कुटुंबांना पक्के घर बांधण्यासाठी अनुदान.",
        "portal": "https://sjsa.maharashtra.gov.in"
    }
}


def evaluate_user_eligibility(profile: ProfileRequest) -> EligibilityAnalysisResponse:
    """
    Evaluates the user's demographic profile against all 20 schemes.
    Returns categorized lists: eligible, conditional, ineligible.
    """
    eligible: List[SchemeEligibilityResult] = []
    conditional: List[SchemeEligibilityResult] = []
    ineligible: List[SchemeEligibilityResult] = []

    # Normalized fields
    age = profile.age
    gender = (profile.gender or "").strip().lower()
    caste = (profile.caste_category or "").strip().upper()
    income = profile.annual_income
    is_domicile = profile.is_maharashtra_domicile if profile.is_maharashtra_domicile is not None else True
    occ = (profile.occupation or "").strip().lower()
    is_farmer = profile.is_farmer or ("farmer" in occ) or ("शेती" in occ) or ("शेतकरी" in occ)
    is_student = profile.is_student or ("student" in occ) or ("विद्यार्थी" in occ)
    is_senior = (age is not None and age >= 60) or ("senior" in occ) or ("वृद्ध" in occ)
    has_disability = profile.has_disability or (profile.disability_percentage and profile.disability_percentage >= 40)
    land = profile.land_area_hectares or 0.0
    ration = (profile.ration_card or "").strip().lower()
    housing = (profile.housing_status or "").strip().lower()

    for sid, meta in SCHEME_EVAL_METADATA.items():
        matched = []
        failed = []
        needs_verif = []

        # Common Domicile Check
        if not is_domicile:
            failed.append("Must be a permanent resident / domicile of Maharashtra State (महाराष्ट्राचा अधिवास आवश्यक).")
        else:
            matched.append("Resident of Maharashtra State.")

        # Scheme specific evaluations:
        if sid == "S001":  # Rajarshi Shahu EBC
            if caste in ["SC", "ST", "OBC", "VJNT", "SBC"]:
                failed.append("Intended for General / Open / EWS / SEBC students not already claiming caste scholarship.")
            else:
                matched.append("General / Open / EWS / SEBC Category.")

            if income is not None:
                if income <= 800000:
                    matched.append(f"Family income ₹{income:,.0f} is within ₹8,00,000 limit.")
                else:
                    failed.append(f"Family income ₹{income:,.0f} exceeds ₹8,00,000 limit.")
            else:
                needs_verif.append("Annual Family Income Certificate (Tahsildar) <= ₹8,00,000 required.")

            if is_student:
                matched.append("Enrolled student.")
            else:
                needs_verif.append("Requires admission to recognized higher education course through CAP round.")

        elif sid == "S002":  # Punjabrao Deshmukh Hostel
            if is_student:
                matched.append("Student in higher professional education.")
            else:
                needs_verif.append("Requires enrollment in professional / technical course.")

            if profile.is_hostel_resident:
                matched.append("Residing in student hostel.")
            else:
                needs_verif.append("Requires proof of residence in college/authorized hostel.")

            if income is not None and income > 800000:
                failed.append(f"Family income exceeds ₹8,00,000 limit.")
            else:
                matched.append("Income within ₹8 Lakh ceiling.")

        elif sid == "S003":  # Post Matric OBC/VJNT/SBC
            if caste in ["OBC", "VJNT", "SBC", "VJ", "NT"]:
                matched.append(f"Belongs to eligible backward category: {caste}.")
            elif caste in ["SC", "ST", "GENERAL", "OPEN"]:
                failed.append(f"Reserved specifically for VJNT, OBC, and SBC categories (Selected: {caste}).")
            else:
                needs_verif.append("Requires valid OBC / VJNT / SBC Caste Certificate and Non-Creamy Layer.")

            if income is not None:
                if income <= 150000:
                    matched.append(f"Income ₹{income:,.0f} qualifies for 100% Scholarship.")
                elif income <= 800000:
                    matched.append(f"Income ₹{income:,.0f} qualifies for Tuition & Exam Freeship.")
                else:
                    failed.append(f"Income ₹{income:,.0f} exceeds maximum ₹8,00,000 limit.")

        elif sid == "S004":  # Savitribai Phule Girl Students
            if gender == "male":
                failed.append("Exclusive to female girl students (फक्त विद्यार्थिनींसाठी).")
            else:
                matched.append("Female student.")

            if caste in ["VJNT", "SBC", "SC", "VJ", "NT"]:
                matched.append(f"Eligible category: {caste}.")
            elif caste in ["GENERAL", "OPEN"]:
                failed.append("Reserved for VJNT and SBC girl students.")
            else:
                needs_verif.append("Caste certificate of VJNT / SBC required.")

            matched.append("No income limit (उत्पन्नाची अट नाही).")

        elif sid == "S005":  # Namo Shetkari
            if is_farmer:
                matched.append("Registered Farmer / Landowner.")
            else:
                needs_verif.append("Requires agricultural land ownership (7/12 extract) registered with PM-KISAN.")

        elif sid == "S006":  # Magel Tyala Shet-Tale
            if is_farmer:
                matched.append("Agricultural Landowner.")
            else:
                failed.append("Applicant must be a farmer owning agricultural land.")

            if land >= 0.60:
                matched.append(f"Land area {land} Ha satisfies minimum 0.60 Ha criteria.")
            elif land > 0:
                failed.append(f"Land area ({land} Ha) is below the minimum required 0.60 Hectare.")
            else:
                needs_verif.append("Requires minimum 0.60 Hectare agricultural land holding.")

        elif sid == "S007":  # Gopinath Munde Shetkari Apghat
            if age is not None:
                if 10 <= age <= 75:
                    matched.append(f"Age {age} is within eligible age bracket (10 to 75 years).")
                else:
                    failed.append(f"Age {age} is outside 10 to 75 years range.")
            if is_farmer:
                matched.append("Farmer / Farm family member.")
            else:
                needs_verif.append("Registered farmer or named family member on 7/12 land record.")

        elif sid == "S008":  # Dr. Babasaheb Ambedkar Krushi Swavalamban
            if caste in ["SC", "NEO-BUDDHIST"]:
                matched.append("Belongs to Scheduled Caste (SC) / Neo-Buddhist.")
            elif caste in ["ST", "OBC", "VJNT", "GENERAL", "OPEN", "EWS"]:
                failed.append(f"Reserved exclusively for SC / Neo-Buddhist farmers (Selected: {caste}).")
            else:
                needs_verif.append("Requires SC Caste Certificate.")

            if is_farmer:
                matched.append("Agricultural landholder.")
            else:
                failed.append("Must be an agricultural landholder.")

            if income is not None:
                if income <= 150000:
                    matched.append(f"Family income ₹{income:,.0f} satisfies limit (<= ₹1.5 Lakhs).")
                else:
                    failed.append(f"Family income ₹{income:,.0f} exceeds ₹1,50,000 limit.")
            else:
                needs_verif.append("Tahsildar Income Certificate <= ₹1,50,000 required.")

        elif sid == "S009":  # Majhi Ladki Bahin
            if gender == "male":
                failed.append("Exclusive to women (फक्त महिलांसाठी).")
            else:
                matched.append("Female beneficiary.")

            if age is not None:
                if 21 <= age <= 65:
                    matched.append(f"Age {age} is within eligible 21 to 65 years.")
                else:
                    failed.append(f"Age {age} is outside the 21 to 65 years limit.")
            else:
                needs_verif.append("Age proof between 21 and 65 years required.")

            if income is not None and income > 250000 and ration not in ["yellow", "orange"]:
                failed.append(f"Income ₹{income:,.0f} exceeds ₹2,50,000 (and no Yellow/Orange ration card).")
            else:
                matched.append("Income <= ₹2.5 Lakhs or Yellow/Orange Ration Card.")

        elif sid == "S010":  # Lek Ladki
            if income is not None and income > 100000 and ration not in ["yellow", "orange"]:
                failed.append("Family income exceeds ₹1 Lakh and family lacks Yellow/Orange ration card.")
            else:
                matched.append("Yellow / Orange ration card family.")
            needs_verif.append("Applies to girl child born on or after 1 April 2023.")

        elif sid == "S011":  # Kanya Van Samruddhi
            if is_farmer:
                matched.append("Farmer family.")
            else:
                needs_verif.append("Requires rural farmer family status.")
            needs_verif.append("Applicable upon the birth of a girl child in the farmer family.")

        elif sid == "S012":  # Annapurna Yojana
            if gender != "male" or profile.has_lpg_connection:
                matched.append("Beneficiary of Ladki Bahin or PM Ujjwala domestic LPG.")
            else:
                needs_verif.append("Requires domestic LPG gas connection under PMUY or Ladki Bahin eligibility.")

        elif sid == "S013":  # Sanjay Gandhi Niradhar
            if is_senior or has_disability:
                matched.append("Destitute senior citizen or Divyang applicant.")
            elif age is not None and age < 65:
                needs_verif.append("Requires proof of disability, critical illness, or destitute widow status.")

            if income is not None:
                if income <= 50000:
                    matched.append(f"Income ₹{income:,.0f} satisfies BPL/destitute criteria.")
                else:
                    failed.append(f"Income ₹{income:,.0f} exceeds destitute limit (₹21,000 - ₹50,000).")
            else:
                needs_verif.append("Income certificate <= ₹21,000 / ₹50,000 required.")

        elif sid == "S014":  # Shravanbal Seva Nivruttivetan
            if age is not None:
                if age >= 65:
                    matched.append(f"Age {age} satisfies senior citizen criterion (>= 65 years).")
                else:
                    failed.append(f"Age {age} is below 65 years.")
            else:
                needs_verif.append("Age proof >= 65 years required.")

            if income is not None:
                if income <= 21000 or ration == "yellow":
                    matched.append("Income / BPL status satisfied.")
                else:
                    failed.append(f"Income ₹{income:,.0f} exceeds ₹21,000 / BPL threshold.")
            else:
                needs_verif.append("Income certificate <= ₹21,000 or BPL Ration card required.")

        elif sid == "S015":  # Matoshri Vrudhashram
            if age is not None:
                if age >= 60:
                    matched.append(f"Age {age} is eligible (>= 60 years).")
                else:
                    failed.append(f"Age {age} is below 60 years.")
            else:
                needs_verif.append("Age proof >= 60 years required.")
            needs_verif.append("Requires certificate of destitute/homeless senior citizen.")

        elif sid == "S016":  # Financial Assistance for Divyang
            if has_disability:
                matched.append(f"Certified Divyang ({profile.disability_percentage or '40+'}% disability).")
            else:
                failed.append("Requires certified disability of 40% or higher.")
            if is_student:
                matched.append("Enrolled in educational course.")
            else:
                needs_verif.append("Requires enrollment in higher/vocational education.")

        elif sid == "S017":  # Ramai Awas
            if caste in ["SC", "NEO-BUDDHIST"]:
                matched.append("Scheduled Caste (SC) / Neo-Buddhist.")
            elif caste in ["ST", "GENERAL", "OPEN", "OBC", "VJNT"]:
                failed.append(f"Reserved for SC and Neo-Buddhist beneficiaries (Selected: {caste}).")
            else:
                needs_verif.append("SC / Neo-Buddhist Caste Certificate required.")

            if housing in ["kutcha", "houseless", "none"]:
                matched.append("Houseless or kutcha shelter.")
            else:
                needs_verif.append("Requires gram panchayat verification of kutcha house / houseless state.")

            if income is not None and income > 300000:
                failed.append(f"Income ₹{income:,.0f} exceeds housing income ceiling (₹1.2L rural / ₹3L urban).")

        elif sid == "S018":  # Shabari Gharkul
            if caste in ["ST", "SCHEDULED TRIBE"]:
                matched.append("Scheduled Tribe (ST) category.")
            elif caste in ["SC", "GENERAL", "OPEN", "OBC", "VJNT"]:
                failed.append(f"Reserved specifically for Scheduled Tribes (ST) (Selected: {caste}).")
            else:
                needs_verif.append("ST Caste Certificate required.")

            if housing in ["kutcha", "houseless", "none"]:
                matched.append("Houseless or kutcha shelter.")
            else:
                needs_verif.append("Requires verification of houselessness / kutcha house.")

            if income is not None and income > 300000:
                failed.append(f"Income ₹{income:,.0f} exceeds housing income ceiling.")

        elif sid == "S019":  # Yashwantrao Chavan Mukt Vasahat
            if caste in ["VJNT", "VJ", "NT", "OBC", "SBC"]:
                matched.append("VJNT / Nomadic Tribe category.")
            elif caste in ["SC", "ST", "GENERAL", "OPEN"]:
                failed.append(f"Reserved for VJNT and nomadic communities (Selected: {caste}).")
            else:
                needs_verif.append("VJNT Caste Certificate required.")

            if income is not None and income > 300000:
                failed.append(f"Income ₹{income:,.0f} exceeds ₹1.2L rural / ₹3L urban limit.")

        elif sid == "S020":  # Punyashlok Ahilyadevi Holkar Gharkul
            if caste in ["DHANGAR", "NT-C", "NTC", "VJNT"]:
                matched.append("Dhangar (NT-C) Community.")
            elif caste in ["SC", "ST", "GENERAL", "OPEN", "OBC"]:
                failed.append(f"Reserved specifically for Dhangar community (Selected: {caste}).")
            else:
                needs_verif.append("Dhangar (NT-C) Caste Certificate required.")

            if income is not None and income > 120000:
                failed.append(f"Income ₹{income:,.0f} exceeds rural ₹1,20,000 ceiling.")

        total_conditions = len(matched) + len(failed) + len(needs_verif)
        matched_count = len(matched)
        match_percentage = int(round((matched_count / total_conditions) * 100)) if total_conditions > 0 else 0
        score = round(matched_count / total_conditions, 2) if total_conditions > 0 else 0.0

        assets = load_scheme_assets(sid)
        scheme_benefits = assets.get("benefits", [])
        scheme_docs = assets.get("required_documents", [])

        # Determine outcome status
        if failed:
            status_en = "Not Eligible"
            status_mr = "अपात्र"
            ineligible.append(SchemeEligibilityResult(
                scheme_id=sid,
                scheme_name_en=meta["name_en"],
                scheme_name_mr=meta["name_mr"],
                category=meta["category"],
                status=status_en,
                status_mr=status_mr,
                match_score=score,
                match_percentage=match_percentage,
                matched_criteria=matched,
                missing_or_failed_criteria=failed,
                verification_needed=needs_verif,
                key_benefit_en=meta["benefit_en"],
                key_benefit_mr=meta["benefit_mr"],
                official_portal_url=meta["portal"],
                benefits=scheme_benefits,
                required_documents=scheme_docs
            ))
        elif needs_verif:
            status_en = "Needs Verification"
            status_mr = "पडताळणी आवश्यक"
            conditional.append(SchemeEligibilityResult(
                scheme_id=sid,
                scheme_name_en=meta["name_en"],
                scheme_name_mr=meta["name_mr"],
                category=meta["category"],
                status=status_en,
                status_mr=status_mr,
                match_score=score,
                match_percentage=match_percentage,
                matched_criteria=matched,
                missing_or_failed_criteria=[],
                verification_needed=needs_verif,
                key_benefit_en=meta["benefit_en"],
                key_benefit_mr=meta["benefit_mr"],
                official_portal_url=meta["portal"],
                benefits=scheme_benefits,
                required_documents=scheme_docs
            ))
        else:
            status_en = "Likely Eligible"
            status_mr = "पात्र (संभाव्य)"
            eligible.append(SchemeEligibilityResult(
                scheme_id=sid,
                scheme_name_en=meta["name_en"],
                scheme_name_mr=meta["name_mr"],
                category=meta["category"],
                status=status_en,
                status_mr=status_mr,
                match_score=score,
                match_percentage=match_percentage,
                matched_criteria=matched,
                missing_or_failed_criteria=[],
                verification_needed=needs_verif,
                key_benefit_en=meta["benefit_en"],
                key_benefit_mr=meta["benefit_mr"],
                official_portal_url=meta["portal"],
                benefits=scheme_benefits,
                required_documents=scheme_docs
            ))

    total = len(SCHEME_EVAL_METADATA)
    summary_en = (
        f"Evaluated {total} Maharashtra Government schemes based on your profile. Found {len(eligible)} likely eligible scheme(s), "
        f"{len(conditional)} scheme(s) requiring document verification, and "
        f"{len(ineligible)} scheme(s) where demographic criteria do not match."
    )
    summary_mr = (
        f"आपल्या माहितीनुसार एकूण {total} शासकीय योजनांची पडताळणी केली. {len(eligible)} योजनांसाठी आपण संभाव्य पात्र आहात, "
        f"{len(conditional)} योजनांसाठी कागदपत्रे व निकषांची पडताळणी आवश्यक आहे, आणि {len(ineligible)} योजनांसाठी निकष जुळत नाहीत."
    )

    return EligibilityAnalysisResponse(
        total_evaluated=total,
        eligible_count=len(eligible),
        conditional_count=len(conditional),
        ineligible_count=len(ineligible),
        eligible_schemes=eligible,
        conditional_schemes=conditional,
        ineligible_schemes=ineligible,
        evaluation_summary_en=summary_en,
        evaluation_summary_mr=summary_mr
    )

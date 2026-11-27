# -*- coding: utf-8 -*-
"""
FastAPI Backend Test Suite:
Tests all endpoints using FastAPI's TestClient:
- GET /health
- GET /schemes
- GET /schemes?category=...
- GET /schemes/{scheme_id} (valid and invalid 404)
- GET /categories
- POST /ask (English query)
- POST /ask (Marathi query)
- POST /ask (Empty question validation 400)
- POST /ask with scheme filter
"""
import sys
from pathlib import Path

# Add backend directory and root directory to sys.path
backend_dir = Path(__file__).resolve().parent
root_dir = backend_dir.parent
for p in [str(root_dir), str(backend_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from fastapi.testclient import TestClient
from backend.main import app, startup_event

client = TestClient(app)

def run_api_tests():
    print("=" * 80)
    print(" FASTAPI BACKEND AUTOMATED TEST SUITE")
    print("=" * 80)

    # Trigger startup event to load RAG components
    startup_event()

    passed = 0
    total = 0

    def assert_test(name, condition, details=""):
        nonlocal passed, total
        total += 1
        if condition:
            passed += 1
            print(f"[PASS] {name} {details}")
        else:
            print(f"[FAIL] {name} {details}")

    # 1. Test GET /health
    resp = client.get("/health")
    assert_test(
        "1. GET /health status code",
        resp.status_code == 200,
        f"(HTTP {resp.status_code})"
    )
    data = resp.json()
    assert_test(
        "   Vector DB status and count",
        data.get("status") == "healthy" and data.get("vector_count", 0) > 0,
        f"(Vectors: {data.get('vector_count')})"
    )

    # 2. Test GET /schemes
    resp = client.get("/schemes")
    assert_test(
        "2. GET /schemes status code",
        resp.status_code == 200,
        f"(HTTP {resp.status_code})"
    )
    data = resp.json()
    assert_test(
        "   Total schemes count == 20",
        data.get("total_schemes") == 20,
        f"(Found: {data.get('total_schemes')})"
    )

    # 3. Test GET /schemes with category filter
    resp = client.get("/schemes?category=Education")
    assert_test(
        "3. GET /schemes?category=Education",
        resp.status_code == 200 and resp.json().get("total_schemes") == 4,
        f"(Found: {resp.json().get('total_schemes')})"
    )

    # 4. Test GET /schemes/{scheme_id} valid
    resp = client.get("/schemes/S001")
    assert_test(
        "4. GET /schemes/S001 (Valid ID)",
        resp.status_code == 200 and resp.json().get("scheme_id") == "S001",
        f"(Name: {resp.json().get('scheme_name', {}).get('en', '')[:30]})"
    )

    # 5. Test GET /schemes/{scheme_id} case-insensitive
    resp = client.get("/schemes/s009")
    assert_test(
        "5. GET /schemes/s009 (Case-insensitive ID)",
        resp.status_code == 200 and resp.json().get("scheme_id") == "S009",
        f"(Scheme: S009 Majhi Ladki Bahin)"
    )

    # 6. Test GET /schemes/{scheme_id} invalid (404)
    resp = client.get("/schemes/INVALID999")
    assert_test(
        "6. GET /schemes/INVALID999 (Invalid ID 404)",
        resp.status_code == 404,
        f"(HTTP {resp.status_code}: {resp.json().get('detail')[:40]}...)"
    )

    # 7. Test GET /categories
    resp = client.get("/categories")
    assert_test(
        "7. GET /categories",
        resp.status_code == 200 and resp.json().get("total_categories") >= 5,
        f"(Categories count: {resp.json().get('total_categories')})"
    )

    # 8. Test POST /ask (Empty question validation 400)
    resp = client.post("/ask", json={"question": "   "})
    assert_test(
        "8. POST /ask (Empty question validation 400)",
        resp.status_code == 400,
        f"(HTTP {resp.status_code}: {resp.json().get('detail')})"
    )

    # 9. Test POST /ask (English query)
    print("\n   Testing POST /ask with English question...")
    resp = client.post("/ask", json={
        "question": "What is the family income limit for Dr. Babasaheb Ambedkar Krushi Swavalamban Yojana?",
        "top_k": 3
    })
    assert_test(
        "9. POST /ask (English query)",
        resp.status_code == 200,
        f"(HTTP {resp.status_code})"
    )
    if resp.status_code == 200:
        ans_data = resp.json()
        has_sources = len(ans_data.get("sources", [])) > 0
        answer_preview = ans_data.get("answer", "")[:100].replace('\n', ' ')
        assert_test(
            "   Grounded response with source citations",
            has_sources,
            f"(Sources: {len(ans_data.get('sources', []))}, Answer preview: {answer_preview}...)"
        )

    # 10. Test POST /ask (Marathi query)
    print("\n   Testing POST /ask with Marathi question...")
    resp = client.post("/ask", json={
        "question": "मुख्यमंत्री माझी लाडकी बहीण योजनेसाठी वयोमर्यादा काय आहे?",
        "top_k": 3
    })
    assert_test(
        "10. POST /ask (Marathi query)",
        resp.status_code == 200,
        f"(HTTP {resp.status_code})"
    )
    if resp.status_code == 200:
        ans_data = resp.json()
        answer_preview = ans_data.get("answer", "")[:100].replace('\n', ' ')
        assert_test(
            "    Grounded Marathi answer",
            len(ans_data.get("sources", [])) > 0,
            f"(Answer preview: {answer_preview}...)"
        )

    # 11. Test POST /ask with scheme_id filter
    print("\n   Testing POST /ask with scheme_id filter...")
    resp = client.post("/ask", json={
        "question": "What is the assistance amount?",
        "scheme_id": "S008",
        "top_k": 3
    })
    assert_test(
        "11. POST /ask with scheme_id filter",
        resp.status_code == 200,
        f"(HTTP {resp.status_code})"
    )

    # 12. Test POST /evaluate-eligibility
    print("\n   Testing POST /evaluate-eligibility...")
    resp = client.post("/evaluate-eligibility", json={
        "age": 28,
        "gender": "Female",
        "caste_category": "OBC",
        "annual_income": 120000,
        "is_maharashtra_domicile": True
    })
    assert_test(
        "12. POST /evaluate-eligibility",
        resp.status_code == 200 and resp.json().get("eligible_count", 0) > 0,
        f"(Eligible: {resp.json().get('eligible_count')}, Conditional: {resp.json().get('conditional_count')})"
    )

    print("\n" + "=" * 80)
    print(f"API TEST RESULTS: {passed}/{total} Passed ({(passed/total)*100:.1f}%)")
    print("=" * 80)

if __name__ == "__main__":
    run_api_tests()

# -*- coding: utf-8 -*-
"""
CLI module:
Interactive Terminal Command-Line Interface for Government Scheme Eligibility Assistant.
Allows asking questions in English or Marathi, viewing grounded answers, inspecting source documents,
and viewing retrieved evidence chunks in debug mode.
"""
import sys
import argparse
from rag_pipeline import RAGPipeline
import config

def run_cli(debug_mode: bool = False):
    print("=" * 80)
    print(" GOVERNMENT SCHEME ELIGIBILITY ASSISTANT — INTERACTIVE TERMINAL")
    print("=" * 80)
    print("Ask any question regarding Maharashtra Government schemes in English or Marathi.")
    print("Commands:")
    print("  'exit' or 'quit'    : Exit the assistant")
    print("  '/debug on|off'     : Toggle retrieved chunk inspection")
    print("  '/filter <ID>'      : Set a scheme filter (e.g., /filter S009 or /filter clear)")
    print("  '/help'             : Show this help message")
    print("=" * 80)

    pipeline = RAGPipeline()
    current_filter_scheme: str = ""
    debug = debug_mode

    while True:
        try:
            prompt_str = f"\n[Scheme Filter: {current_filter_scheme or 'None'}] Enter question (EN/MR) > "
            user_input = input(prompt_str).strip()

            if not user_input:
                continue

            # Command Handling
            if user_input.lower() in ["exit", "quit", "q"]:
                print("Exiting Government Scheme Eligibility Assistant. Namaskar!")
                break

            if user_input.lower() == "/help":
                print("Commands:")
                print("  'exit' or 'quit'    : Exit the assistant")
                print("  '/debug on'         : Turn on chunk inspection")
                print("  '/debug off'        : Turn off chunk inspection")
                print("  '/filter <ID>'      : Filter by scheme ID (e.g. /filter S009)")
                print("  '/filter clear'     : Remove scheme filter")
                continue

            if user_input.lower().startswith("/debug"):
                parts = user_input.split()
                if len(parts) > 1 and parts[1].lower() == "off":
                    debug = False
                    print("Debug mode: OFF")
                else:
                    debug = True
                    print("Debug mode: ON (Retrieved chunks will be displayed)")
                continue

            if user_input.lower().startswith("/filter"):
                parts = user_input.split()
                if len(parts) > 1:
                    val = parts[1].strip().upper()
                    if val in ["CLEAR", "NONE", "OFF"]:
                        current_filter_scheme = ""
                        print("Scheme filter removed.")
                    else:
                        current_filter_scheme = val
                        print(f"Scheme filter set to: {current_filter_scheme}")
                else:
                    print(f"Current scheme filter: {current_filter_scheme or 'None'}")
                continue

            # Execute Query
            print("\nSearching official government documents & generating response...")
            scheme_id_param = current_filter_scheme if current_filter_scheme else None
            response = pipeline.query(question=user_input, top_k=config.TOP_K, scheme_id=scheme_id_param)

            # Display Answer
            print("\n" + "=" * 80)
            print(" ASSISTANT RESPONSE")
            print("=" * 80)
            print(response["answer"])

            # Display Sources & References
            print("\n" + "-" * 80)
            print(" OFFICIAL SOURCES & CITATIONS")
            print("-" * 80)
            if response["sources"]:
                for idx, src in enumerate(response["sources"], 1):
                    s_id = src.get("scheme_id", "")
                    s_name = src.get("scheme_name", "")
                    doc = src.get("document_name", "")
                    page = src.get("page_number", "N/A")
                    score = src.get("similarity", 0.0)
                    print(f" {idx}. [{s_id}] {doc} (Page {page}) [Match: {score:.2f}] — {s_name}")
            else:
                print(" None cited (No high-relevance evidence passed similarity threshold).")

            if response["official_links"]:
                print("\n Official Portals:")
                for link in response["official_links"]:
                    print(f"  • {link}")

            # Debug Chunks
            if debug and response["retrieved_chunks"]:
                print("\n" + "-" * 80)
                print(f" [DEBUG] RETRIEVED CHUNKS ({len(response['retrieved_chunks'])})")
                print("-" * 80)
                for idx, chk in enumerate(response["retrieved_chunks"], 1):
                    meta = chk["metadata"]
                    print(f"\n--- Chunk {idx} [ID: {chk['chunk_id']}] (Score: {chk['similarity']:.3f}) ---")
                    print(f"Source: {meta.get('document_name')} | Page: {meta.get('page_number')} | Scheme: {meta.get('scheme_id')}")
                    print(chk["text"][:300] + ("..." if len(chk["text"]) > 300 else ""))

            print("=" * 80)

        except KeyboardInterrupt:
            print("\nSession interrupted. Exiting.")
            break
        except Exception as e:
            print(f"\n[Error processing request]: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CLI for Government Scheme Eligibility Assistant.")
    parser.add_argument("--debug", "-d", action="store_true", help="Start with debug mode enabled.")
    args = parser.parse_args()

    run_cli(debug_mode=args.debug)

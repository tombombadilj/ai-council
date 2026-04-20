#!/usr/bin/env python3
"""
council.py — calls OpenAI and Gemini in parallel, returns JSON.
Usage: python council.py "question" [--file /path/to/file]
"""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path

import openai
import google.genai as genai
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

TIMEOUT = 10


def call_openai(prompt: str) -> str:
    client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        timeout=TIMEOUT,
    )
    return response.choices[0].message.content


def call_gemini(prompt: str) -> str:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    return response.text


def run_council(prompt: str) -> dict:
    results = {"openai": None, "gemini": None, "errors": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        future_openai = executor.submit(call_openai, prompt)
        future_gemini = executor.submit(call_gemini, prompt)
        try:
            results["openai"] = future_openai.result(timeout=TIMEOUT + 2)
        except Exception as e:
            results["errors"].append(f"OpenAI: {e}")
        try:
            results["gemini"] = future_gemini.result(timeout=TIMEOUT + 2)
        except Exception as e:
            results["errors"].append(f"Gemini: {e}")
    return results


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    elif suffix == ".docx":
        import docx
        doc = docx.Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    else:
        return path.read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--file", default=None)
    args = parser.parse_args()

    prompt = args.question
    if args.file:
        prompt = f"{args.question}\n\nContext from attached file:\n{extract_text(args.file)}"

    result = run_council(prompt)
    print(json.dumps(result))


if __name__ == "__main__":
    main()

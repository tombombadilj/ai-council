import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import council


def test_call_openai_returns_content():
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "OpenAI response"
    with patch("council.openai.OpenAI") as mock_client_class:
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response
        result = council.call_openai("test question")
    assert result == "OpenAI response"


def test_call_gemini_returns_text():
    mock_response = MagicMock()
    mock_response.text = "Gemini response"
    with patch("council.genai.Client") as mock_client_class:
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        mock_client.models.generate_content.return_value = mock_response
        result = council.call_gemini("test question")
    assert result == "Gemini response"


def test_run_council_returns_both_responses():
    with patch("council.call_openai", return_value="OpenAI answer"), \
         patch("council.call_gemini", return_value="Gemini answer"):
        result = council.run_council("test question")
    assert result["openai"] == "OpenAI answer"
    assert result["gemini"] == "Gemini answer"
    assert result["errors"] == []


def test_run_council_handles_openai_failure():
    with patch("council.call_openai", side_effect=Exception("API error")), \
         patch("council.call_gemini", return_value="Gemini answer"):
        result = council.run_council("test question")
    assert result["openai"] is None
    assert result["gemini"] == "Gemini answer"
    assert any("OpenAI" in e for e in result["errors"])


def test_run_council_handles_gemini_failure():
    with patch("council.call_openai", return_value="OpenAI answer"), \
         patch("council.call_gemini", side_effect=Exception("API error")):
        result = council.run_council("test question")
    assert result["openai"] == "OpenAI answer"
    assert result["gemini"] is None
    assert any("Gemini" in e for e in result["errors"])


def test_extract_text_plain_text(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("Hello world")
    assert council.extract_text(str(f)) == "Hello world"


def test_extract_text_markdown(tmp_path):
    f = tmp_path / "test.md"
    f.write_text("# Title\nContent")
    assert council.extract_text(str(f)) == "# Title\nContent"


def test_extract_text_pdf(tmp_path):
    fake_pdf = tmp_path / "test.pdf"
    fake_pdf.write_bytes(b"fake")
    mock_page = MagicMock()
    mock_page.extract_text.return_value = "PDF content"
    mock_pdf_ctx = MagicMock()
    mock_pdf_ctx.__enter__ = MagicMock(return_value=mock_pdf_ctx)
    mock_pdf_ctx.__exit__ = MagicMock(return_value=False)
    mock_pdf_ctx.pages = [mock_page]
    with patch("pdfplumber.open", return_value=mock_pdf_ctx):
        result = council.extract_text(str(fake_pdf))
    assert result == "PDF content"


def test_extract_text_docx(tmp_path):
    fake_docx = tmp_path / "test.docx"
    fake_docx.write_bytes(b"fake")
    mock_para = MagicMock()
    mock_para.text = "DOCX paragraph"
    mock_doc = MagicMock()
    mock_doc.paragraphs = [mock_para]
    with patch("docx.Document", return_value=mock_doc):
        result = council.extract_text(str(fake_docx))
    assert result == "DOCX paragraph"

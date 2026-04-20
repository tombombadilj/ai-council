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
    with patch("council.genai.configure"), \
         patch("council.genai.GenerativeModel") as mock_model_class:
        mock_model = MagicMock()
        mock_model_class.return_value = mock_model
        mock_model.generate_content.return_value = mock_response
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

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.app.ai_review import ai_is_configured, review_with_ai


class AzureAIReviewTests(unittest.TestCase):
    def test_reads_azure_settings_and_uses_deployment_name(self) -> None:
        settings = {
            "AI_PROVIDER": "azure",
            "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com/",
            "AZURE_OPENAI_API_KEY": "test-key",
            "OPENAI_API_VERSION": "2024-02-01",
        }
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content='{"findings":[]}'))
            ]
        )
        with (
            patch.dict(os.environ, settings, clear=True),
            patch("backend.app.ai_review.AzureOpenAI") as azure_client,
        ):
            azure_client.return_value.chat.completions.create.return_value = response

            self.assertTrue(ai_is_configured())
            self.assertEqual(review_with_ai("print('ok')", "main.py"), [])

        azure_client.assert_called_once_with(
            azure_endpoint="https://example.openai.azure.com/",
            api_key="test-key",
            api_version="2024-02-01",
            timeout=60,
            max_retries=1,
        )
        azure_client.return_value.chat.completions.create.assert_called_once()
        call = azure_client.return_value.chat.completions.create.call_args.kwargs
        self.assertEqual(call["model"], "gpt-4o")
        self.assertEqual(call["response_format"], {"type": "json_object"})
        self.assertIn("avoid-dynamic-execution", call["messages"][0]["content"])

    def test_azure_is_not_configured_when_api_key_is_missing(self) -> None:
        settings = {
            "AI_PROVIDER": "azure",
            "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com/",
        }
        with patch.dict(os.environ, settings, clear=True):
            self.assertFalse(ai_is_configured())


if __name__ == "__main__":
    unittest.main()

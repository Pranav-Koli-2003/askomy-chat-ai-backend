"""
API tests for AskOmy Chat AI.

Run:
    python manage.py test askomy_ai

Gemini is mocked in the AI endpoint test, so tests do not make paid API
requests and do not require a real GOOGLE_API_KEY_Project.
"""
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from .models import chat_history, chat_instruction, chat_title


class AskOmyAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="test-user",
            email="test@example.com",
            password="StrongTestPass123!",
        )
        self.other_user = User.objects.create_user(
            username="other-user",
            email="other@example.com",
            password="StrongTestPass123!",
        )
        self.instruction = chat_instruction.objects.create(
            user_instruction_id=self.user.id,
            temperature_instruction=0.5,
            system_instruction="You are a helpful assistant.",
            user_system_instruction="Be concise.",
        )
        self.title = chat_title.objects.create(
            user_chat_title_id=self.user.id,
            chat_title="Test conversation",
        )
        self.other_title = chat_title.objects.create(
            user_chat_title_id=self.other_user.id,
            chat_title="Private conversation",
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.user)

    def test_create_account_requires_fields(self):
        response = self.client.post(
            "/api/Create_account/",
            {"user_name": "new-user"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_create_account_creates_user_and_default_settings(self):
        response = self.client.post(
            "/api/Create_account/",
            {
                "user_name": "new-user",
                "user_email": "new@example.com",
                "user_password": "StrongTestPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())

        created_user = User.objects.get(email="new@example.com")
        self.assertTrue(
            chat_instruction.objects.filter(
                user_instruction_id=created_user.id
            ).exists()
        )
        self.assertTrue(
            chat_title.objects.filter(
                user_chat_title_id=created_user.id
            ).exists()
        )
        self.assertIn("access", response.data["jwt_tokens"])
        self.assertIn("refresh", response.data["jwt_tokens"])

    def test_create_account_rejects_duplicate_email(self):
        response = self.client.post(
            "/api/Create_account/",
            {
                "user_name": "duplicate-user",
                "user_email": self.user.email,
                "user_password": "StrongTestPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_login_success(self):
        response = self.client.post(
            "/api/login/",
            {
                "user_email": self.user.email,
                "user_password": "StrongTestPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user_email"], self.user.email)
        self.assertIn("access", response.data["jwt_tokens"])

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            "/api/login/",
            {
                "user_email": self.user.email,
                "user_password": "wrong-password",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_login_rejects_unknown_email(self):
        response = self.client.post(
            "/api/login/",
            {
                "user_email": "missing@example.com",
                "user_password": "StrongTestPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_verify_user_requires_authentication(self):
        response = self.client.get("/api/verify_user/")
        self.assertEqual(response.status_code, 401)

    def test_verify_user_returns_authenticated_user(self):
        self.authenticate()
        response = self.client.get("/api/verify_user/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user_email"], self.user.email)
        self.assertEqual(response.data["user_verified"], "True")

    def test_system_instruction_requires_authentication(self):
        response = self.client.get("/api/system_instruction/")
        self.assertEqual(response.status_code, 401)

    def test_system_instruction_can_be_updated(self):
        self.authenticate()
        response = self.client.put(
            "/api/system_instruction/",
            {
                "temperature_instruction": 0.7,
                "system_instruction": "Answer in simple English.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.instruction.refresh_from_db()
        self.assertAlmostEqual(self.instruction.temperature_instruction, 0.7)
        self.assertEqual(
            self.instruction.user_system_instruction,
            "Answer in simple English.",
        )

    def test_system_instruction_can_be_retrieved(self):
        self.authenticate()
        response = self.client.get("/api/system_instruction/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("temperature_instruction", response.data)
        self.assertIn("system_instruction", response.data)

    def test_new_chat_requires_authentication(self):
        response = self.client.get("/api/new_chat/")
        self.assertEqual(response.status_code, 401)

    def test_new_chat_can_be_created_and_listed(self):
        self.authenticate()
        create_response = self.client.post(
            "/api/new_chat/",
            {"chat_title": "CI test chat"},
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.data["chat_title"], "CI test chat")

        list_response = self.client.get("/api/new_chat/")
        self.assertEqual(list_response.status_code, 200)
        self.assertTrue(
            any(item["chat_title"] == "CI test chat"
                for item in list_response.data)
        )

    def test_new_chat_uses_greeting_for_empty_title(self):
        self.authenticate()
        response = self.client.post(
            "/api/new_chat/",
            {"chat_title": ""},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["chat_title"], "Greeting")

    def test_user_cannot_delete_another_users_chat(self):
        self.authenticate()
        response = self.client.delete(
            "/api/new_chat/",
            {"chat_title_id": self.other_title.id},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            chat_title.objects.filter(id=self.other_title.id).exists()
        )

    def test_user_can_delete_own_chat(self):
        self.authenticate()
        response = self.client.delete(
            "/api/new_chat/",
            {"chat_title_id": self.title.id},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            chat_title.objects.filter(id=self.title.id).exists()
        )

    def test_chat_history_returns_only_current_users_records(self):
        self.authenticate()
        own_history = chat_history.objects.create(
            user_chat_id=self.user.id,
            chat_history_title_id=self.title.id,
            user_chat_prompt="Hello",
            askomy_chat_response="Hi there",
        )
        chat_history.objects.create(
            user_chat_id=self.other_user.id,
            chat_history_title_id=self.other_title.id,
            user_chat_prompt="Secret",
            askomy_chat_response="Private response",
        )

        response = self.client.post(
            "/api/AskOmy_chat_history/",
            {"chat_title_id": self.title.id},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], own_history.id)

    @patch("askomy_ai.views.client")
    def test_askomy_ai_saves_mocked_gemini_response(self, mocked_client):
        self.authenticate()
        mocked_client.models.generate_content_stream.return_value = [
            MagicMock(text="Mocked "),
            MagicMock(text="Gemini answer"),
        ]

        response = self.client.post(
            "/api/AskOmy_Ai/",
            {
                "chat_title_id": self.title.id,
                "user_prompt": "Explain CI/CD briefly.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["askomy"], "Mocked Gemini answer")
        self.assertTrue(
            chat_history.objects.filter(
                user_chat_id=self.user.id,
                chat_history_title_id=self.title.id,
                user_chat_prompt="Explain CI/CD briefly.",
                askomy_chat_response="Mocked Gemini answer",
            ).exists()
        )
        mocked_client.models.generate_content_stream.assert_called_once()

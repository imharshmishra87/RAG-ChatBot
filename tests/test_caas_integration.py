"""
Comprehensive CaaS (Chatbot-as-a-Service) Multi-Tenant & Decoupled Auth Integration Tests.

Validates:
1. Tenant Registration & API Key generation via Admin Console.
2. Programmatic transcript ingestion via API Key (X-API-Key).
3. Student Chat Decoupling: external students can stream questions without internal accounts.
4. Chat History Retrieval: external students can retrieve their history using X-Tenant-ID.
5. Pinecone Multi-Tenant Namespacing: vector queries and storage are strictly isolated per tenant.
"""

import unittest
from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient
from app.main import app
from app.Core.database import get_db
from app.Model.model import Tenant, ChatMessages


class TestCaaSIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app, raise_server_exceptions=False)

        # 1. Login as Admin
        admin_login = cls.client.post(
            "/login",
            data={"username": "admin@example.com", "password": "Password123!"},
        )
        assert admin_login.status_code == 200, f"Admin login failed: {admin_login.text}"
        cls.admin_token = admin_login.json()["access_token"]
        cls.admin_headers = {"Authorization": f"Bearer {cls.admin_token}"}

    def test_01_admin_creates_tenant_and_gets_api_key(self):
        tenant_payload = {
            "tenant_id": "test_org_alpha",
            "name": "Alpha Online Academy",
            "allowed_domains": "https://alpha.example.com",
        }
        # Delete if pre-existing from previous run
        db = next(get_db())
        try:
            existing = db.query(Tenant).filter(Tenant.tenant_id == "test_org_alpha").first()
            if existing:
                db.delete(existing)
                db.commit()
        finally:
            db.close()

        res = self.client.post(
            "/admin/tenants",
            json=tenant_payload,
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(data["tenant_id"], "test_org_alpha")
        self.assertEqual(data["name"], "Alpha Online Academy")
        self.assertTrue(data["api_key"].startswith("caas_live_"))

        # Save for subsequent tests
        TestCaaSIntegration.alpha_api_key = data["api_key"]

    def test_02_duplicate_tenant_creation_fails(self):
        tenant_payload = {
            "tenant_id": "test_org_alpha",
            "name": "Duplicate Alpha",
            "allowed_domains": "*",
        }
        res = self.client.post(
            "/admin/tenants",
            json=tenant_payload,
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("already exists", res.json().get("detail", ""))

    def test_03_ingestion_without_api_key_fails(self):
        payload = {
            "course_id": "math_101",
            "video_id": "calc_01",
            "video_title": "Introduction to Calculus",
            "transcript": "A" * 120,
        }
        res = self.client.post("/api/v1/transcripts/upload", json=payload)
        self.assertEqual(res.status_code, 401)

    def test_04_ingestion_with_invalid_api_key_fails(self):
        payload = {
            "course_id": "math_101",
            "video_id": "calc_01",
            "video_title": "Introduction to Calculus",
            "transcript": "A" * 120,
        }
        res = self.client.post(
            "/api/v1/transcripts/upload",
            json=payload,
            headers={"X-API-Key": "caas_live_invalid_key_9999999999999999999"},
        )
        self.assertEqual(res.status_code, 401)
        self.assertIn("Invalid API Key", res.json().get("detail", ""))

    def test_05_ingestion_with_valid_api_key_succeeds_and_namespaces(self):
        payload = {
            "course_id": "alpha_cs50",
            "video_id": "lec_01_binary",
            "video_title": "Binary and Algorithms",
            "transcript": "Computers store numbers using binary, where electrical switches represent 0 and 1. " * 5,
        }
        headers = {"X-API-Key": self.alpha_api_key}

        # Mock Pinecone add_documents to avoid external network delays
        with patch("app.Services.Embedding_Generation.vectorstore.add_documents") as mock_add:
            mock_add.return_value = ["doc_id_1"]
            res = self.client.post(
                "/api/v1/transcripts/upload",
                json=payload,
                headers=headers,
            )
            self.assertEqual(res.status_code, 201, res.text)
            data = res.json()
            self.assertEqual(data["status"], "success")
            self.assertEqual(data["tenant_id"], "test_org_alpha")

            # Verify namespace was strictly passed to Pinecone as the tenant_id!
            mock_add.assert_called_once()
            _, kwargs = mock_add.call_args
            self.assertEqual(kwargs.get("namespace"), "test_org_alpha")

    def test_06_tenant_me_endpoint_with_api_key(self):
        headers = {"X-API-Key": self.alpha_api_key}
        res = self.client.get("/api/v1/tenant/me", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["tenant_id"], "test_org_alpha")
        self.assertEqual(data["name"], "Alpha Online Academy")
        self.assertTrue(data["is_api_key"])

    def test_07_decoupled_external_student_chat_stream(self):
        """
        Tests that an external student can chat with ONLY X-Tenant-ID
        and NO user login / password / auth cookies.
        """
        payload = {
            "input": "Explain how binary works",
            "course_id": "alpha_cs50",
            "video_id": "lec_01_binary",
            "session_id": "ext-student-session-777",
            "external_user_id": "canvas_student_user_42",
        }
        headers = {"X-Tenant-ID": "test_org_alpha"}

        # Mock vector search and Gemini stream
        with patch(
            "app.routers.caas_api.model.chat_stream",
            return_value=iter(["Binary ", "is ", "base-2."]),
        ) as mock_stream:
            res = self.client.post(
                "/api/v1/chat/stream",
                json=payload,
                headers=headers,
            )
            self.assertEqual(res.status_code, 200, res.text)
            self.assertIn("text/event-stream", res.headers.get("content-type", ""))

            # Verify chat was logged to DB with tenant_id and NO user_id (decoupled!)
            db = next(get_db())
            try:
                msg = (
                    db.query(ChatMessages)
                    .filter(
                        ChatMessages.session_id == "ext-student-session-777",
                        ChatMessages.tenant_id == "test_org_alpha",
                    )
                    .first()
                )
                self.assertIsNotNone(msg)
                self.assertIsNone(msg.user_id)  # Decoupled from internal User table!
                self.assertEqual(msg.external_user_id, "canvas_student_user_42")
                self.assertEqual(msg.role, "Student")
            finally:
                db.close()

    def test_08_decoupled_external_student_chat_history(self):
        """
        Tests that the external student can fetch history for their session.
        """
        headers = {"X-Tenant-ID": "test_org_alpha"}
        res = self.client.get(
            "/api/v1/chat/history/ext-student-session-777",
            headers=headers,
        )
        self.assertEqual(res.status_code, 200)
        history = res.json()
        self.assertGreaterEqual(len(history), 1)
        self.assertEqual(history[0]["session_id"], "ext-student-session-777")

    def test_09_multi_tenant_vector_isolation(self):
        """
        Verifies that similarity_search passes namespace=tenant_id
        preventing Tenant A from retrieving Tenant B's data.
        """
        from app.Services.Embedding_Generation import Repository

        repo = Repository()
        with patch("app.Services.Embedding_Generation.vectorstore.similarity_search") as mock_search:
            mock_search.return_value = [
                MagicMock(metadata={"video_title": "Isolated Doc"})
            ]

            # Query under test_org_alpha
            repo.similarity_search(
                query="binary",
                course_id="alpha_cs50",
                video_id="lec_01_binary",
                tenant_id="test_org_alpha",
            )
            mock_search.assert_called_with(
                query="binary",
                filter={"course_id": "alpha_cs50", "video_id": "lec_01_binary"},
                namespace="test_org_alpha",
            )


if __name__ == "__main__":
    unittest.main()

"""Self-contained smoke tests for the simplified YouTube RAG Chatbot."""

import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

os.environ["DATABASE_URL"] = "sqlite:///./tmp_core_test.db"
os.environ["ADMIN_API_KEY"] = "test-admin-key-123"
os.environ["PINECONE_API_KEY"] = "test-pinecone-key"
os.environ["GEMINI_API_KEY"] = "test-gemini-key"
os.environ["HF_TOKEN"] = "test-hf-token"
os.environ["ENABLE_DOCS"] = "false"

# Stub Pinecone & Gemini before importing app.main
from langchain_core.documents import Document

fake_pc = types.ModuleType("app.Vectordb.pinecone_config")
fake_vs = MagicMock()
fake_vs.add_documents.return_value = ["doc-1"]
fake_vs.similarity_search.return_value = [
    Document(
        page_content="FastAPI handles REST requests.",
        metadata={"course_id": "c1", "video_id": "v1", "video_title": "Intro"},
    )
]
fake_pc.pineconevectorstore = lambda: fake_vs
sys.modules["app.Vectordb.pinecone_config"] = fake_pc

with patch("langchain_google_genai.ChatGoogleGenerativeAI", return_value=MagicMock()):
    from starlette.testclient import TestClient
    from app.Core.database import base, engine
    from app.Services.cleanup import cleanup_inactive_chats
    from app.main import app


class TestCoreChatbot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.metadata.create_all(bind=engine)
        cls.client = TestClient(app, raise_server_exceptions=True)

    @classmethod
    def tearDownClass(cls):
        try:
            os.remove("./tmp_core_test.db")
        except OSError:
            pass

    def test_01_health_and_docs_hidden(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "OK")
        self.assertEqual(self.client.get("/docs").status_code, 404)
        self.assertEqual(self.client.get("/redoc").status_code, 404)
        self.assertEqual(self.client.get("/openapi.json").status_code, 404)

    def test_02_root_redirects_to_demo_and_widget_loads(self):
        r = self.client.get("/", follow_redirects=False)
        self.assertIn(r.status_code, (302, 307))
        self.assertEqual(r.headers["location"], "/app/external_lms_demo.html")
        demo = self.client.get("/app/external_lms_demo.html")
        self.assertEqual(demo.status_code, 200)
        self.assertIn("youtubeId", demo.text)
        widget = self.client.get("/app/embed/widget.js")
        self.assertEqual(widget.status_code, 200)
        self.assertIn("/chat/stream", widget.text)

    def test_03_videos_require_admin_api_key(self):
        payload = {
            "course_id": "c1",
            "video_id": "v1",
            "video_title": "Intro",
            "transcript": "Lecture content about FastAPI and RAG pipelines. " * 5,
        }
        self.assertEqual(self.client.post("/videos/upload", json=payload).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/videos/upload", json=payload, headers={"X-API-Key": "wrong"}
            ).status_code,
            401,
        )
        ok = self.client.post(
            "/videos/upload",
            json=payload,
            headers={"X-API-Key": "test-admin-key-123"},
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["status"], "success")

    def test_04_video_update_and_delete(self):
        headers = {"X-API-Key": "test-admin-key-123"}
        r = self.client.put(
            "/videos/c1/v1",
            json={"transcript": "Updated lecture transcript text. " * 6},
            headers=headers,
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.delete("/videos/c1/v1", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete("/videos/c1", headers=headers).status_code, 200)

    def test_05_chat_stream_and_history(self):
        with patch(
            "app.routers.chat.chatbot.chat_stream",
            return_value=iter(["FastAPI ", "rocks!"]),
        ):
            r = self.client.post(
                "/chat/stream",
                json={
                    "input": "What framework?",
                    "course_id": "c1",
                    "video_id": "v1",
                    "session_id": "sess-1",
                },
            )
            self.assertEqual(r.status_code, 200)
            self.assertIn("data: [DONE]", r.text)
            self.assertIn("FastAPI ", r.text)

        hist = self.client.get("/chat/history/sess-1")
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(len(hist.json()), 2)

    def test_06_chat_video_not_found_and_cleanup(self):
        from app.Services.ChatGeneration import VideoNotFoundError

        with patch(
            "app.routers.chat.chatbot.chat",
            side_effect=VideoNotFoundError("not found"),
        ):
            r = self.client.post(
                "/chat/",
                json={
                    "input": "hi",
                    "course_id": "missing",
                    "video_id": "missing",
                    "session_id": "sess-2",
                },
            )
            self.assertEqual(r.status_code, 404)

        cleanup_inactive_chats()


if __name__ == "__main__":
    unittest.main()

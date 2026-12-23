"""
Integration tests for Authentication & Chat Header Contract.
Tests FastAPI app endpoints with TestClient.
"""

import unittest
from starlette.testclient import TestClient
from app.main import app


class TestAuthAndChatIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app, raise_server_exceptions=False)

    def test_01_health_check(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("status"), "OK")

    def test_02_chat_without_auth_returns_401(self):
        payload = {
            "input": "Explain RAG architecture",
            "course_id": "genai bootcamp 2026",
            "video_id": "yt rag course 101",
            "session_id": "session-test-01"
        }
        response = self.client.post("/chat/", json=payload)
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertIn("Missing authentication cookies", data.get("detail", ""))

    def test_03_login_returns_bearer_token(self):
        login_data = {
            "username": "student@example.com",
            "password": "Password123!"
        }
        response = self.client.post("/login", data=login_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("access_token", data)
        self.assertEqual(data.get("token_type"), "bearer")
        self.assertEqual(data.get("user", {}).get("email"), "student@example.com")

    def test_04_me_endpoint_with_bearer_token(self):
        # 1. Login
        login_res = self.client.post(
            "/login",
            data={"username": "student@example.com", "password": "Password123!"}
        )
        token = login_res.json()["access_token"]

        # 2. Call /me with Bearer token
        me_res = self.client.get(
            "/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(me_res.status_code, 200)
        user_info = me_res.json()
        self.assertEqual(user_info.get("email"), "student@example.com")
        self.assertEqual(user_info.get("role"), "Student")

    def test_05_chat_with_bearer_token_passes_auth(self):
        # 1. Login
        login_res = self.client.post(
            "/login",
            data={"username": "student@example.com", "password": "Password123!"}
        )
        token = login_res.json()["access_token"]

        # 2. Call /chat/ with Bearer token
        payload = {
            "input": "Explain embeddings in this lecture",
            "course_id": "genai bootcamp 2026",
            "video_id": "yt rag course 101",
            "session_id": "session-test-auth-passed"
        }
        chat_res = self.client.post(
            "/chat/",
            json=payload,
            headers={"Authorization": f"Bearer {token}"}
        )

        # It must NOT return 401 Unauthorized
        self.assertNotEqual(chat_res.status_code, 401)
        # It will be 200 (if transcript found) or 404 (if transcript not uploaded for this test ID)
        self.assertIn(chat_res.status_code, [200, 404])

    def test_06_multi_course_video_scoped_retrieval(self):
        login_res = self.client.post(
            "/login",
            data={"username": "student@example.com", "password": "Password123!"}
        )
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Query course 1 / video 1
        res1 = self.client.post("/chat/", json={
            "input": "What framework handles incoming REST requests?",
            "course_id": "genai_bootcamp_2026",
            "video_id": "yt_rag_course_101",
            "session_id": "sess-test-c1-v1"
        }, headers=headers)
        self.assertEqual(res1.status_code, 200)
        self.assertIn("FastAPI", res1.json().get("AI", ""))

        # Query course 2 / video 2
        res2 = self.client.post("/chat/", json={
            "input": "What does asyncio schedule without multi-threading overhead?",
            "course_id": "python_course",
            "video_id": "py_002",
            "session_id": "sess-test-c2-v2"
        }, headers=headers)
        self.assertEqual(res2.status_code, 200)
        self.assertIn("tasks", res2.json().get("AI", "").lower())

    def test_07_chat_stream_sse_endpoint(self):
        login_res = self.client.post(
            "/login",
            data={"username": "student@example.com", "password": "Password123!"}
        )
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Unauthenticated /chat/stream returns 401
        unauth_res = self.client.post("/chat/stream", json={
            "input": "test",
            "course_id": "genai_bootcamp_2026",
            "video_id": "yt_rag_course_101",
            "session_id": "sess-stream-test"
        })
        self.assertEqual(unauth_res.status_code, 401)

        # 2. Authenticated stream returns text/event-stream
        stream_res = self.client.post("/chat/stream", json={
            "input": "What framework handles incoming requests?",
            "course_id": "genai_bootcamp_2026",
            "video_id": "yt_rag_course_101",
            "session_id": "sess-stream-test"
        }, headers=headers)
        self.assertEqual(stream_res.status_code, 200)
        self.assertIn("text/event-stream", stream_res.headers.get("content-type", ""))

        # 3. Verify SSE stream chunks and terminal [DONE] marker
        body_text = stream_res.text
        self.assertIn("data: {", body_text)
        self.assertIn("FastAPI", body_text)
        self.assertIn("data: [DONE]", body_text)

    def test_08_rbac_instructor_endpoints(self):
        # 1. Student cannot access /Instructor/upload (Expect 403)
        st_login = self.client.post("/login", data={"username": "student@example.com", "password": "Password123!"})
        st_token = st_login.json()["access_token"]
        st_res = self.client.post("/Instructor/upload", json={
            "course_id": "test_c",
            "video_id": "test_v",
            "video_title": "Test Title",
            "transcript": "A short test transcript that satisfies min length requirements for the test suite."
        }, headers={"Authorization": f"Bearer {st_token}"})
        self.assertEqual(st_res.status_code, 403)

        # 2. Instructor passes role authorization check on /Instructor/upload
        inst_login = self.client.post("/login", data={"username": "john.doe@example.com", "password": "Password123!"})
        inst_token = inst_login.json()["access_token"]
        # Delete non-existent video returns 404 from repo search, not 403
        del_res = self.client.delete("/Instructor/course/nonexistent/video/nonexistent", headers={"Authorization": f"Bearer {inst_token}"})
        self.assertNotEqual(del_res.status_code, 403)

    def test_09_rbac_admin_endpoints(self):
        # 1. Student cannot access /admin/course/{id} (Expect 403)
        st_login = self.client.post("/login", data={"username": "student@example.com", "password": "Password123!"})
        st_token = st_login.json()["access_token"]
        st_res = self.client.delete("/admin/course/test_course", headers={"Authorization": f"Bearer {st_token}"})
        self.assertEqual(st_res.status_code, 403)

        # 2. Instructor cannot access /admin/course/{id} (Expect 403)
        inst_login = self.client.post("/login", data={"username": "john.doe@example.com", "password": "Password123!"})
        inst_token = inst_login.json()["access_token"]
        inst_res = self.client.delete("/admin/course/test_course", headers={"Authorization": f"Bearer {inst_token}"})
        self.assertEqual(inst_res.status_code, 403)

        # 3. Admin passes role authorization on /admin/course/{id}
        adm_login = self.client.post("/login", data={"username": "admin@example.com", "password": "Password123!"})
        adm_token = adm_login.json()["access_token"]
        adm_res = self.client.delete("/admin/course/test_course", headers={"Authorization": f"Bearer {adm_token}"})
        self.assertEqual(adm_res.status_code, 200)


if __name__ == "__main__":
    unittest.main()

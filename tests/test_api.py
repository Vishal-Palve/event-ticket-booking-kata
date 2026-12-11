import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.api import create_app


def instant(days):
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


class BookingAPI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = directory.name + "/test.sqlite"
        self.client = TestClient(create_app(self.path))
        self.user = self.register("guest@example.org")

    def register(self, email):
        body = {"email": email, "password": "a long test password"}
        self.assertEqual(self.client.post("/api/auth/register", json=body).status_code, 201)
        response = self.client.post("/api/auth/login", json=body)
        self.assertEqual(response.status_code, 200)
        return {"Authorization": "Bearer " + response.json()["token"]}

    def test_authentication_and_persistence(self):
        self.assertEqual(self.client.get("/api/events").status_code, 401)
        self.assertEqual(self.client.get("/api/events", headers=self.user).json(), [])
        restarted = TestClient(create_app(self.path))
        self.assertEqual(restarted.get("/api/events", headers=self.user).status_code, 200)
        self.assertEqual(self.client.post("/api/auth/register", json={
            "email": "GUEST@example.org", "password": "longpassword"}).status_code, 409)
        self.assertEqual(self.client.post("/api/auth/login", json={
            "email": "guest@example.org", "password": "incorrect"}).status_code, 401)
        self.assertEqual(self.client.get("/api/events", headers={
            "Authorization": "Bearer invalid"}).status_code, 401)

    def test_public_registration_cannot_choose_admin(self):
        result = self.client.post("/api/auth/register", json={
            "email": "new@example.org", "password": "longpassword", "role": "admin"})
        self.assertEqual(result.status_code, 422)

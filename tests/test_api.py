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

    def admin(self):
        from backend.store import connection
        headers = self.register("organiser@example.org")
        with connection(self.path, write=True) as db:
            db.execute("UPDATE users SET role='admin' WHERE email='organiser@example.org'")
        return headers

    def event(self, **changes):
        return dict({"code": "PUNE-01", "name": "After Hours", "venue": "Pune Hall",
                     "category": "concert", "starts_at": instant(2),
                     "price_paise": 12550, "seats": 4}, **changes)

    def create(self, admin, **changes):
        response = self.client.post("/api/events", headers=admin, json=self.event(**changes))
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["id"]

    def test_event_lifecycle_and_permissions(self):
        admin = self.admin()
        first = self.create(admin)
        path = f"/api/events/{first}"
        second = self.create(admin, code="TWO")
        for method, url, body in [("POST", "/api/events", self.event()),
                                  ("PUT", path, self.event()), ("DELETE", path, None),
                                  ("POST", path+"/add-seats", {"seats": 5})]:
            self.assertEqual(self.client.request(method, url, json=body,
                                                 headers=self.user).status_code, 403)
        for method, url in [("post", "/api/events"), ("put", f"/api/events/{second}")]:
            result = getattr(self.client, method)(url, headers=admin, json=self.event(code="pune-01"))
            self.assertEqual(result.status_code, 409)
            self.assertIn("code", result.json()["detail"].lower())
        self.assertEqual(self.client.put(path, headers=admin, json=self.event(name="Encore")).json()["name"], "Encore")
        self.assertEqual(self.client.post(path+"/add-seats", headers=admin, json={"seats": 3}).json()["seats"], 7)
        self.assertEqual(self.client.delete(path, headers=admin).status_code, 204)

    def test_search_filters_and_time_order(self):
        admin = self.admin()
        first = self.create(admin)
        self.create(admin, code="PAST", starts_at=instant(-1))
        self.create(admin, code="LATE", name="Design Lab", category="conference",
                    venue="Studio", price_paise=50000, starts_at=instant(8))
        listed = self.client.get("/api/events", headers=self.user).json()
        self.assertEqual([x["code"] for x in listed], ["PUNE-01", "LATE"])
        for key, value in {"name":"hours", "venue":"pune", "category":"concert",
                           "date_to":instant(4), "max_price":12550}.items():
            rows = self.client.get("/api/events/search", params={key:value}, headers=self.user).json()
            self.assertEqual([r["id"] for r in rows], [first])
        for key, value in {"date_from":instant(4), "min_price":50000}.items():
            rows = self.client.get("/api/events/search", params={key:value}, headers=self.user).json()
            self.assertEqual([r["code"] for r in rows], ["LATE"])

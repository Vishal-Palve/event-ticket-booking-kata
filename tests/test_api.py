import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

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

    def test_booking_snapshot_ownership_and_refund(self):
        admin = self.admin()
        event_id = self.create(admin)
        path = f"/api/events/{event_id}"
        booking = self.client.post(path+"/book", headers=self.user, json={"tickets":2})
        self.assertEqual(booking.status_code, 201)
        cancel = f"/api/bookings/{booking.json()['id']}/cancel"
        self.client.put(path, headers=admin, json={k:v for k,v in
            self.event(price_paise=20000).items() if k != "seats"})
        self.assertEqual(self.client.get("/api/bookings/me", headers=admin).json(), [])
        record, = self.client.get("/api/bookings/me", headers=self.user).json()
        self.assertEqual((record["total_paise"], record["tickets"], record["status"]),
                         (25100, 2, "confirmed"))
        self.assertIsNotNone(datetime.fromisoformat(record["booked_at"]).tzinfo)
        self.assertEqual(self.client.post(cancel, headers=admin).status_code, 403)
        self.assertEqual(self.client.delete(path, headers=admin).status_code, 409)
        self.assertEqual(self.client.post(cancel, headers=self.user).json()["status"], "cancelled")
        self.assertEqual(self.client.post(cancel, headers=self.user).status_code, 409)
        self.assertEqual(self.client.get("/api/events", headers=self.user).json()[0]["seats"], 4)

    def test_invalid_ticket_counts_leave_inventory_untouched(self):
        event_id = self.create(self.admin())
        for tickets in [0, -1, 1.5, True, "2", None, 5]:
            with self.subTest(tickets=tickets):
                result = self.client.post(f"/api/events/{event_id}/book",
                                          json={"tickets":tickets}, headers=self.user)
                self.assertIn(result.status_code, [409, 422])
        self.assertEqual(self.client.get("/api/events", headers=self.user).json()[0]["seats"], 4)
        self.assertEqual(self.client.get("/api/bookings/me", headers=self.user).json(), [])

    def test_started_event_blocks_booking_and_cancellation(self):
        admin = self.admin()
        path = f"/api/events/{self.create(admin)}"
        book = lambda: self.client.post(path+"/book", headers=self.user, json={"tickets":1})
        booking_id = book().json()["id"]
        data = self.event(starts_at=instant(-1))
        del data["seats"]
        self.client.put(path, json=data, headers=admin)
        self.assertEqual(book().status_code, 409)
        self.assertEqual(self.client.post(f"/api/bookings/{booking_id}/cancel",
                                         headers=self.user).status_code, 409)

    def test_two_buyers_compete_for_last_seat(self):
        event_id = self.create(self.admin(), seats=1)
        buyers = [self.user, self.register("second@example.org")]
        def buy(headers):
            return self.client.post(f"/api/events/{event_id}/book", headers=headers,
                                    json={"tickets":1}).status_code
        with ThreadPoolExecutor(max_workers=2) as workers:
            self.assertEqual(sorted(workers.map(buy, buyers)), [201, 409])
        self.assertEqual(self.client.get("/api/events", headers=self.user).json()[0]["seats"], 0)

    def test_missing_resources_and_invalid_filters(self):
        admin = self.admin()
        for method, url, data, headers in [
            ("post", "/api/bookings/991/cancel", None, self.user),
            ("post", "/api/events/991/book", {"tickets":1}, self.user),
            ("delete", "/api/events/991", None, admin),
            ("put", "/api/events/991", self.event(), admin)
        ]:
            with self.subTest(url=url, method=method):
                self.assertEqual(self.client.request(method, url, json=data,
                                                     headers=headers).status_code, 404)
        self.assertEqual(self.client.get("/api/events/search?min_price=20&max_price=10",
                                         headers=self.user).status_code, 422)

    def test_invalid_inventory_changes_do_not_mutate_event(self):
        admin = self.admin()
        event_id = self.create(admin, seats=1000000)
        path = f"/api/events/{event_id}"
        for seats in [-1, 0, True, 1.25, 1]:
            with self.subTest(seats=seats):
                self.assertEqual(self.client.post(path+"/add-seats", json={"seats":seats},
                                                  headers=admin).status_code, 422)
        for changes in [{"price_paise":-1}, {"seats":-1}, {"starts_at":"2030-01-01T10:00"},
                        {"name":"  "}, {"code":"two words"}]:
            self.assertEqual(self.client.put(path, json=self.event(**changes),
                                             headers=admin).status_code, 422)
        row, = self.client.get("/api/events", headers=self.user).json()
        self.assertEqual(row["seats"], 1000000)

    def test_concurrent_cancellations_restore_inventory_once(self):
        path = f"/api/events/{self.create(self.admin(), seats=1)}"
        booking = self.client.post(path+"/book", json={"tickets":1}, headers=self.user).json()
        def cancel(_):
            return self.client.post(f"/api/bookings/{booking['id']}/cancel",
                                    headers=self.user).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(cancel, range(2))), [200, 409])
        self.assertEqual(self.client.get("/api/events", headers=self.user).json()[0]["seats"], 1)

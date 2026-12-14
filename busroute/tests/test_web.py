import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import run_web


class WebApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_web.build_backend()

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.network_path = Path(self.temporary_directory.name) / "routes.txt"
        self.network_patch = mock.patch.object(run_web, "NETWORK_FILE", self.network_path)
        self.network_patch.start()
        run_web.write_network(
            ["Delhi", "Noida", "Ghaziabad", "Meerut", "Haridwar"],
            [
                {"from_city_id": 0, "to_city_id": 1, "distance": 4},
                {"from_city_id": 1, "to_city_id": 2, "distance": 3},
                {"from_city_id": 2, "to_city_id": 3, "distance": 2},
                {"from_city_id": 3, "to_city_id": 4, "distance": 5},
                {"from_city_id": 0, "to_city_id": 2, "distance": 10},
            ],
        )
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), run_web.BusRouteHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join(timeout=3)
        self.network_patch.stop()
        self.temporary_directory.cleanup()

    def request_json(self, path, method="GET", payload=None, headers=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request_headers = dict(headers or {})
        if payload is not None:
            request_headers["Content-Type"] = "application/json"
        request = Request(
            self.base_url + path,
            data=data,
            headers=request_headers,
            method=method,
        )
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def test_shortest_distance_returns_each_leg(self):
        status, result = self.request_json(
            "/api/route?source=0&destination=4&preference=distance"
        )
        self.assertEqual(status, 200)
        self.assertEqual(result["path"], ["Delhi", "Noida", "Ghaziabad", "Meerut", "Haridwar"])
        self.assertEqual(result["distance"], 14)
        self.assertEqual([leg["distance"] for leg in result["legs"]], [4, 3, 2, 5])

    def test_fewest_stops_can_choose_a_longer_direct_route(self):
        status, result = self.request_json(
            "/api/route?source=0&destination=2&preference=stops"
        )
        self.assertEqual(status, 200)
        self.assertEqual(result["path"], ["Delhi", "Ghaziabad"])
        self.assertEqual(result["distance"], 10)

    def test_city_and_route_changes_persist_and_reindex(self):
        status, result = self.request_json(
            "/api/cities", "POST", {"name": "Rishikesh"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(result["cities"][-1]["name"], "Rishikesh")

        status, result = self.request_json(
            "/api/routes",
            "POST",
            {"from_city_id": 4, "to_city_id": 5, "distance": 6},
        )
        self.assertEqual(status, 200)
        route_id = result["routes"][-1]["id"]

        status, result = self.request_json(
            f"/api/routes/{route_id}",
            "PUT",
            {"from_city_id": 4, "to_city_id": 5, "distance": 7},
        )
        self.assertEqual(status, 200)
        self.assertEqual(result["routes"][-1]["distance"], 7)

        status, result = self.request_json(f"/api/routes/{route_id}", "DELETE")
        self.assertEqual(status, 200)
        status, result = self.request_json("/api/cities/5", "PUT", {"name": "Dehradun"})
        self.assertEqual(status, 200)
        status, result = self.request_json("/api/cities/5", "DELETE")
        self.assertEqual(status, 200)
        self.assertEqual(len(result["cities"]), 5)

    def test_invalid_changes_are_rejected_without_writing(self):
        original = self.network_path.read_text(encoding="utf-8")
        status, result = self.request_json(
            "/api/cities", "POST", {"name": "  DELHI "}
        )
        self.assertEqual(status, 400)
        self.assertIn("already exists", result["error"]["message"])
        self.assertEqual(self.network_path.read_text(encoding="utf-8"), original)

        status, result = self.request_json(
            "/api/routes", "POST",
            {"from_city_id": 0, "to_city_id": 1, "distance": -1},
        )
        self.assertEqual(status, 400)
        self.assertIn("Distance", result["error"]["message"])

    def test_connected_city_cannot_be_removed_before_its_routes(self):
        status, result = self.request_json("/api/cities/0", "DELETE")
        self.assertEqual(status, 400)
        self.assertIn("routes before deleting", result["error"]["message"])

    def test_cross_origin_network_changes_are_rejected(self):
        request = Request(
            self.base_url + "/api/cities",
            data=json.dumps({"name": "Blocked"}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": "http://example.test",
            },
            method="POST",
        )
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            result = json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 403)
            self.assertIn("Cross-origin", result["error"]["message"])

    def test_same_origin_network_changes_are_allowed(self):
        request = Request(
            self.base_url + "/api/cities",
            data=json.dumps({"name": "Local City"}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": self.base_url,
            },
            method="POST",
        )
        with urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
            self.assertEqual(result["cities"][-1]["name"], "Local City")

    def test_public_mutations_require_admin_token_and_https_origin(self):
        token = "test-admin-token-that-is-long-enough"
        origin = f"https://127.0.0.1:{self.server.server_port}"
        with mock.patch.object(run_web, "PUBLIC_MODE", True), mock.patch.object(
            run_web, "ADMIN_TOKEN", token
        ):
            status, result = self.request_json(
                "/api/cities",
                "POST",
                {"name": "Blocked"},
                {"Origin": origin},
            )
            self.assertEqual(status, 401)
            self.assertEqual(result["error"]["code"], "unauthorized")

            status, result = self.request_json(
                "/api/cities",
                "POST",
                {"name": "Allowed"},
                {
                    "Origin": origin,
                    "Authorization": f"Bearer {token}",
                },
            )
            self.assertEqual(status, 200)
            self.assertEqual(result["cities"][-1]["name"], "Allowed")
            self.assertTrue(result["admin_auth_required"])

            status, result = self.request_json(
                "/api/admin/status",
                headers={"Authorization": f"Bearer {token}"},
            )
            self.assertEqual(status, 200)
            self.assertTrue(result["authorized"])

    def test_public_mutations_reject_http_origins(self):
        token = "test-admin-token-that-is-long-enough"
        with mock.patch.object(run_web, "PUBLIC_MODE", True), mock.patch.object(
            run_web, "ADMIN_TOKEN", token
        ):
            status, result = self.request_json(
                "/api/cities",
                "POST",
                {"name": "Blocked"},
                {
                    "Origin": self.base_url,
                    "Authorization": f"Bearer {token}",
                },
            )
            self.assertEqual(status, 403)
            self.assertIn("Cross-origin", result["error"]["message"])

    def test_missing_persistent_network_is_seeded_once(self):
        target = Path(self.temporary_directory.name) / "persistent" / "routes.txt"
        seed_content = (run_web.PROJECT_ROOT / "data" / "routes.txt").read_text(
            encoding="utf-8"
        )
        with mock.patch.object(run_web, "NETWORK_FILE", target):
            run_web.initialize_network()
            self.assertEqual(target.read_text(encoding="utf-8"), seed_content)
            target.write_text("operator-managed network\n", encoding="utf-8")
            run_web.initialize_network()
            self.assertEqual(
                target.read_text(encoding="utf-8"),
                "operator-managed network\n",
            )

    def test_health_endpoint_reports_ready(self):
        status, result = self.request_json("/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(result, {"status": "ok"})


if __name__ == "__main__":
    unittest.main()

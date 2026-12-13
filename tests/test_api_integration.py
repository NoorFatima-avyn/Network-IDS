import unittest
from app import app


class TestAPIIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_status_endpoint(self):
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.get_json(), dict)

    def test_stats_endpoint(self):
        response = self.client.get("/api/stats")
        self.assertEqual(response.status_code, 200)

    def test_packets_endpoint(self):
        response = self.client.get("/api/packets")
        self.assertEqual(response.status_code, 200)

    def test_alerts_endpoint(self):
        response = self.client.get("/api/alerts")
        self.assertEqual(response.status_code, 200)

    def test_events_endpoint(self):
        response = self.client.get("/api/events")
        self.assertEqual(response.status_code, 200)

    def test_history_endpoint(self):
        response = self.client.get("/api/stats/history?minutes=60")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
    
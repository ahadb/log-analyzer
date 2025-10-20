"""
API integration tests for log analyzer endpoints.
Tests the FastAPI endpoint with actual HTTP requests.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Test the health check endpoint."""

    def test_health_check_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "redis" in data


class TestAnalyzeEndpoint:
    """Test the /api/analyze endpoint."""

    @pytest.fixture
    def valid_log_file(self):
        content = """192.168.1.1 - - [08/Oct/2024:13:55:36 -0700] "GET /index.html HTTP/1.1" 200 2326
192.168.1.2 - - [09/Oct/2024:13:56:10 -0700] "POST /login HTTP/1.1" 302 512
192.168.1.3 - - [10/Oct/2024:13:57:02 -0700] "GET /dashboard HTTP/1.1" 200 5462
192.168.1.4 - - [11/Oct/2024:13:57:55 -0700] "GET /logout HTTP/1.1" 404 321
192.168.1.1 - - [12/Oct/2024:13:58:22 -0700] "GET /index.html HTTP/1.1" 200 2326"""
        return ("test.log", content.encode(), "text/plain")

    def test_analyze_successful_upload(self, valid_log_file):
        response = client.post("/api/analyze", files={"file": valid_log_file})

        assert response.status_code == 200
        data = response.json()

        assert "total_requests" in data
        assert "unique_ips" in data
        assert "top_urls" in data
        assert "status_distribution" in data
        assert "total_bytes" in data
        assert "methods" in data
        assert data["total_requests"] == 5
        assert data["unique_ips"] == 4

    def test_analyze_with_status_code_filter(self, valid_log_file):
        response = client.post(
            "/api/analyze?status_code=200", files={"file": valid_log_file}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total_requests"] == 3

    def test_analyze_with_date_range_filter(self, valid_log_file):
        response = client.post(
            "/api/analyze?start_date=2024-10-09&end_date=2024-10-11",
            files={"file": valid_log_file},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total_requests"] == 3

    def test_analyze_empty_file_returns_400(self):
        empty_file = ("empty.log", b"", "text/plain")
        response = client.post("/api/analyze", files={"file": empty_file})

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "empty" in data["detail"].lower()

    def test_analyze_invalid_date_format_returns_400(self, valid_log_file):
        response = client.post(
            "/api/analyze?start_date=2024/10/01", files={"file": valid_log_file}
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "Invalid date format" in data["detail"]

    def test_analyze_response_matches_schema(self, valid_log_file):
        response = client.post("/api/analyze", files={"file": valid_log_file})

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data["total_requests"], int)
        assert isinstance(data["unique_ips"], int)
        assert isinstance(data["top_urls"], list)
        assert isinstance(data["status_distribution"], dict)
        assert isinstance(data["total_bytes"], int)
        assert isinstance(data["methods"], dict)

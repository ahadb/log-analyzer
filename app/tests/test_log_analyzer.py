"""
Unit tests for log analyzer service layer.
Tests core parsing, filtering, and error handling logic.
"""

import pytest
from io import BytesIO
from fastapi import UploadFile, HTTPException
from app.services.log_analyzer import (
    analyze_log_file,
    parse_and_analyze_logs,
    parse_date,
)


# Test data: valid Apache Common Log Format entries
VALID_LOG_DATA = """192.168.1.1 - - [08/Oct/2024:13:55:36 -0700] "GET /index.html HTTP/1.1" 200 2326
192.168.1.2 - - [09/Oct/2024:13:56:10 -0700] "POST /login HTTP/1.1" 302 512
192.168.1.3 - - [10/Oct/2024:13:57:02 -0700] "GET /dashboard HTTP/1.1" 200 5462
192.168.1.4 - - [11/Oct/2024:13:57:55 -0700] "GET /logout HTTP/1.1" 404 321
192.168.1.1 - - [12/Oct/2024:13:58:22 -0700] "GET /index.html HTTP/1.1" 200 2326"""


def create_upload_file(content: str, filename: str = "test.log") -> UploadFile:
    """Helper to create UploadFile for testing."""
    return UploadFile(filename=filename, file=BytesIO(content.encode("utf-8")))


class TestParseAndAnalyzeLogs:
    """Test the core log parsing and statistics calculation."""

    def test_parse_valid_logs_no_filters(self):
        result = parse_and_analyze_logs(VALID_LOG_DATA, None, None, None, None)

        assert result["total_requests"] == 5
        assert result["unique_ips"] == 4
        assert result["total_bytes"] == 2326 + 512 + 5462 + 321 + 2326
        assert result["status_distribution"]["200"] == 3
        assert result["status_distribution"]["302"] == 1
        assert result["status_distribution"]["404"] == 1
        assert result["methods"]["GET"] == 4
        assert result["methods"]["POST"] == 1
        assert "/index.html" in result["top_urls"]

    def test_filter_by_status_code(self):
        result = parse_and_analyze_logs(VALID_LOG_DATA, None, None, 200, None)

        assert result["total_requests"] == 3
        assert result["status_distribution"]["200"] == 3
        assert "404" not in result["status_distribution"]

    def test_filter_by_ip_address(self):
        result = parse_and_analyze_logs(VALID_LOG_DATA, None, None, None, "192.168.1.1")

        assert result["total_requests"] == 2
        assert result["unique_ips"] == 1

    def test_filter_by_date_range(self):
        result = parse_and_analyze_logs(
            VALID_LOG_DATA, "2024-10-09", "2024-10-11", None, None
        )

        assert result["total_requests"] == 3

    def test_multiple_filters_combined(self):
        result = parse_and_analyze_logs(
            VALID_LOG_DATA, "2024-10-08", "2024-10-12", 200, "192.168.1.1"
        )

        assert result["total_requests"] == 2

    def test_empty_file_raises_error(self):
        with pytest.raises(HTTPException) as exc_info:
            parse_and_analyze_logs("", None, None, None, None)

        assert exc_info.value.status_code == 400
        assert "No valid log entries" in exc_info.value.detail

    def test_malformed_lines_skipped(self):
        mixed_data = VALID_LOG_DATA + "\n\nthis is garbage\n   \n"
        result = parse_and_analyze_logs(mixed_data, None, None, None, None)

        assert result["total_requests"] == 5


class TestDateParsing:
    """Test date parsing and validation."""

    def test_parse_valid_date(self):
        result = parse_date("2024-10-15")
        assert result is not None
        assert result.year == 2024
        assert result.month == 10
        assert result.day == 15

    def test_invalid_date_format_raises_error(self):
        with pytest.raises(HTTPException) as exc_info:
            parse_date("2024/10/15")

        assert exc_info.value.status_code == 400
        assert "Invalid date format" in exc_info.value.detail
        assert "YYYY-MM-DD" in exc_info.value.detail


class TestAnalyzeLogFileEndToEnd:
    """End-to-end tests for the main analyze_log_file function."""

    async def test_analyze_valid_file(self):
        file = create_upload_file(VALID_LOG_DATA)
        result = await analyze_log_file(file)

        assert "total_requests" in result
        assert "unique_ips" in result
        assert "top_urls" in result
        assert "status_distribution" in result
        assert "total_bytes" in result
        assert "methods" in result
        assert result["total_requests"] == 5
        assert result["unique_ips"] == 4

    async def test_analyze_with_filters(self):
        file = create_upload_file(VALID_LOG_DATA)
        result = await analyze_log_file(
            file, start_date="2024-10-09", end_date="2024-10-11"
        )

        assert result["total_requests"] == 3

    async def test_analyze_empty_file(self):
        file = create_upload_file("")

        with pytest.raises(HTTPException) as exc_info:
            await analyze_log_file(file)

        assert exc_info.value.status_code == 400

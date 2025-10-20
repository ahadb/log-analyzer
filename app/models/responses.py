from pydantic import BaseModel, Field


class AnalysisResponse(BaseModel):
    total_requests: int = Field(..., description="Total number of parsed log entries")
    unique_ips: int = Field(..., description="Count of distinct client IP addresses")
    top_urls: list[str] = Field(..., description="Top 5 most visited URLs")
    status_distribution: dict[str, int] = Field(
        ..., description="Request count per HTTP status code"
    )
    total_bytes: int = Field(
        ..., description="Total bytes transferred across all requests"
    )
    methods: dict[str, int] = Field(..., description="Request count per HTTP method")

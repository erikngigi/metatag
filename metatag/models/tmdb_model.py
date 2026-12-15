"""TMDB API Model Component.

Manages data fetching, network request orchestration, and expection handling
for interacting with Metahub TMDB API endpoints.
"""

import os
from typing import Any, Literal, Optional

import httpx
from dotenv import load_dotenv
from pydantic import ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from metatag.models.schemas.tmdb import TMDBSearchResultSchema

MediaType = Literal["series", "movie"]

load_dotenv()


class TMDBModel:
    """Handles data fetching specifically for the TMDB API using httpx."""

    def __init__(self) -> None:
        self.base_url = "https://metahub.ericngigi.com/api/v1/tmdb"
        api_key = os.getenv("METAHUB_API_KEY")
        if not api_key:
            raise RuntimeError("METAHUB_API_KEY is not set. Add it to your .env file.")
        # Using a HTTPX client handles connection pooling efficiently
        self.client = httpx.Client(
            timeout=10.0,
            headers={"Metahub": api_key},
        )

    # Automatically retry on network timeouts or server-side errors (5xx/429)
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError)),
        reraise=True,
    )
    def _make_request(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        """Internal helper to enforce request rules and catch errors."""
        response = self.client.get(url, params=params)

        # If status code is 429 (Rate Limited) or 5xx (Server Error) raise and exception to trigger a retry
        if response.status_code == 429 or response.status_code >= 500:
            response.raise_for_status()

        return response

    def fuzzy_search(self, title: str, media_type: MediaType) -> list[TMDBSearchResultSchema]:
        """Searches the aggregator's TMDB multi endpoint for movies and/or series.

        Args:
            title: Free-text title to search for.
            media_type: "series" or "movie" to restrict results. None returns both.

        Returns:
            A list of validated search results (empty when nothing matches.)
        """
        search_url = f"{self.base_url}/search"

        params: dict[str, str] = {"title": title, "media_type": media_type}

        try:
            response = self._make_request(search_url, params=params)

            # Specific Client-Side Route Actions
            if response.status_code == 404:
                return []

            # If any other unexpected 4xx error occurs (e.g., 400 Bad Request)
            response.raise_for_status()

            raw_results = response.json()

            search_results: list[TMDBSearchResultSchema] = []

            for item in raw_results:
                try:
                    search_results.append(TMDBSearchResultSchema(**item))
                except ValidationError:
                    # Skip malformed entries instead of failing the whole search
                    continue

            return search_results

        except httpx.HTTPStatusError as e:
            print(f"Client Error: {e.response.status_code} while querying the aggregator API.")
            print(e.response.text)
            return []
        except httpx.HTTPError:
            print("Network Error: the aggregator API is completely unreachable right now.")
            return []

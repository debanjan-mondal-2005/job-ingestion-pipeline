import feedparser
import httpx

from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup

from app.config import settings
from app.sources.base import FetchResult

def parse_published_date(value):
    if not value:
        return None

    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError):
        print(f"Could not parse published date: {value}")
        return None

def parse_title(title):
    if not title:
        return "", ""

    if ":" in title:
        company, job_title = title.split(":", 1)

        return company.strip(), job_title.strip()

    return "", title.strip()

def clean_description(html):
    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    return soup.get_text(" ", strip=True)

def fetch_jobs() -> FetchResult:
    try:
        response = httpx.get(
            settings.source_url,
            timeout=settings.request_timeout
        )

        response.raise_for_status()

        feed = feedparser.parse(response.content)

        if feed.bozo:
            print("Warning: The RSS feed may have formatting problems.")

        if not feed.entries:
            print("The RSS feed returned no job listings.")

            return FetchResult(
                success=True,
                jobs=[],
                error="empty_feed",
                retryable=False
            )

        jobs = []

        for entry in feed.entries:
            company, title = parse_title(
                entry.get("title", "")
            )
            job = {
                "title": title,
                "company": company,
                "location": entry.get("region", "").strip() or None,
                "description": clean_description(
                entry.get("summary", "")
                ),
                "url": entry.get("link", "").strip(),
                "source": "weworkremotely",
                "published_at": parse_published_date(
                entry.get("published")
                )
            }

            jobs.append(job)

        return FetchResult(
            success=True,
            jobs=jobs
        )

    except httpx.TimeoutException:
        print("The job source request timed out.")

        return FetchResult(
            success=False,
            jobs=[],
            error="timeout",
            retryable=True
        )

    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code

        if status_code == 429:
            print("The job source is rate-limiting our requests.")

            return FetchResult(
                success=False,
                jobs=[],
                error="rate_limited",
                retryable=True
            )

        print(f"Job source returned HTTP {status_code}.")

        return FetchResult(
            success=False,
            jobs=[],
            error=f"http_{status_code}",
            retryable=False
        )

    except httpx.RequestError as error:
        print(f"Could not connect to the job source: {error}")

        return FetchResult(
            success=False,
            jobs=[],
            error="request_error",
            retryable=True
        )

    except Exception as error:
        print(f"Unexpected error while reading the job feed: {error}")

        return FetchResult(
            success=False,
            jobs=[],
            error="unexpected_error",
            retryable=False
        )
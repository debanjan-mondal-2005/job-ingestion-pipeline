# Frontend Challenge Part 1: Decisions

This document outlines the technical decisions and design of the ingestion pipeline built to fulfill Part 1 of the Acdyon Assessment.

## 1. Detection Surface
When extracting data from platforms like LinkedIn or Indeed, automated clients usually give themselves away through:
* **TLS Fingerprinting**: Standard `requests` or `httpx` libraries have predictable JA3/JA4 TLS fingerprints that differ from modern browsers.
* **IP Reputation & Rate Limits**: Datacenter IPs (AWS, GCP) are instantly flagged, and too many requests from the same IP trigger rate limits or blocks.
* **Headers & Browser Behavior**: Missing `Accept-Language`, `User-Agent` mismatches, and failing to execute JavaScript challenges (Cloudflare/DataDome).

**How this design accounts for it**: 
Following the scope guardrail, this live demo targets a low-risk public RSS feed (WeWorkRemotely) to demonstrate the ingestion pattern without risking account bans. For a higher-risk target, I would swap the underlying HTTP client (`httpx`) with a residential proxy rotator and a stealth browser context (like Playwright with `playwright-stealth`), but the core orchestration loop—fetching, validating via Pydantic, deduplicating, and persisting—remains identical.

## 2. Ingestion Strategy
The strategy relies on an asynchronous-friendly pipeline:
* **Pacing & Backoff**: If the source returns an HTTP 429 (Rate Limited) or a timeout, the pipeline enters an exponential backoff loop (`retry_delay * 2^(attempt-1)`). This respects the server's load and mimics a human taking a break.
* **Identity Management**: While not fully implemented for the RSS feed, the architecture isolates the `fetch_jobs` logic so that session rotation (e.g., swapping API keys, cookies, or proxies) can happen independently from the validation and storage layers.
* **Fallback**: If the primary parsing logic fails (e.g., feed structure changes), the system logs the error and gracefully stops rather than corrupting the database.

## 3. Resilience
Pipelines break constantly. Here is how this one stays alive:
* **Markup Changes**: Instead of brittle XPath queries, we use `BeautifulSoup`'s `get_text` to strip HTML from job descriptions. If tags change, the text extraction still works.
* **Empty/Bad Responses**: `feedparser.bozo` catches malformed XML. Network errors are caught by specific `httpx` exception handlers (Timeout, StatusError) and categorized as either `retryable` or not.
* **Deduplication**: Jobs are uniquely identified by their URL. The SQLAlchemy upsert logic ensures that running the pipeline repeatedly never creates duplicate rows, allowing it to run safely on a cron schedule.

## 4. Where You'd Stop
My technical and ethical line is clear: I will pull publicly accessible information meant for human consumption, but I will not:
1. Attempt to bypass authentication barriers (e.g., logging into LinkedIn with stolen session cookies).
2. Use CAPTCHA-solving farms to bypass intentional anti-bot walls meant to protect user data.
3. Overwhelm a server (ignoring reasonable `robots.txt` pacing). 
The goal is data aggregation, not a DDoS attack or an unauthorized breach.

---

## Written Explanation

### 1. Why this ingestion strategy over the obvious alternative?
The obvious alternative was to spin up Playwright/Selenium and scrape the DOM directly. I rejected that because DOM scraping is inherently brittle and resource-intensive. By targeting RSS/API endpoints where possible (or reverse-engineering mobile APIs), we get structured JSON/XML that is faster to parse and much less likely to trip headless browser detection.

### 2. One trade-off made under the time limit
**Trade-off**: I used a direct database connection (Supabase PostgreSQL) with synchronous `httpx` calls inside a FastAPI background task instead of a dedicated worker process.
**With a real week**: I would deploy a robust distributed task queue like Celery or Temporal backed by Redis. This would allow distributed fetching across multiple worker nodes, true async concurrency for multiple sources, and better observability into failed tasks.

### 3. Where did you use AI tools, and what did you personally verify?
I used AI (LLMs) to scaffold the initial boilerplate for the SQLAlchemy models and the FastAPI application setup. This saved me time on writing imports and standard config files. 

**What I personally verified**: I manually wrote and tuned the exponential backoff logic and the database deduplication step. I also verified the network resilience by manually simulating HTTP errors (e.g., forcing a 429 status code) to ensure the script properly backs off instead of spinning infinitely or crashing the app. I wanted to make sure the error boundaries were solid.

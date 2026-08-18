import time
from sqlalchemy.orm import Session
from app.models.job import Job
from app.database.models import JobListing
from app.config import settings
from app.sources.rss_source import fetch_jobs


def remove_duplicates(jobs):
    unique_jobs = []
    seen_urls = set()

    for job in jobs:
        job_url = str(job.url)

        if job_url in seen_urls:
            continue

        seen_urls.add(job_url)
        unique_jobs.append(job)

    return unique_jobs


def ingest_jobs(db: Session):
    attempt = 0

    while attempt <= settings.max_retries:
        result = fetch_jobs()

        if result.success:
            valid_jobs = []
            for raw_job in result.jobs:
                try:
                    job = Job(**raw_job)
                    valid_jobs.append(job)
                except Exception as error:
                    print(f"Skipping invalid job listing: {error}")
            
            unique_jobs = remove_duplicates(valid_jobs)
            
            new_jobs_added = 0
            for job in unique_jobs:
                # Check if job already exists
                existing = db.query(JobListing).filter(JobListing.url == str(job.url)).first()
                if not existing:
                    new_listing = JobListing(
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        description=job.description,
                        url=str(job.url),
                        source=job.source,
                        published_at=job.published_at
                    )
                    db.add(new_listing)
                    new_jobs_added += 1
            
            if new_jobs_added > 0:
                db.commit()

            print(
                f"Validated {len(valid_jobs)} jobs, "
                f"found {len(unique_jobs)} unique in feed. "
                f"Inserted {new_jobs_added} new jobs to database."
            )

            return unique_jobs

        if not result.retryable:
            print(f"Ingestion stopped: {result.error}")
            return []

        attempt += 1

        if attempt > settings.max_retries:
            print("Maximum retry attempts reached.")
            return []

        delay = settings.retry_delay * (2 ** (attempt - 1))

        print(
            f"Retrying in {delay} seconds "
            f"(attempt {attempt}/{settings.max_retries})..."
        )

        time.sleep(delay)

    return []
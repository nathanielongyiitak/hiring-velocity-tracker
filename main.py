import argparse
import json
import logging
import sqlite3
import hashlib
import os
from scraper import scrape_greenhouse_board
from transformer import transform_job_data

# Define the output directory
OUTPUT_DIR = "output"

# Create the output directory if it does not exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Configure logging to route into the output folder
logging.basicConfig(
    filename=os.path.join(OUTPUT_DIR, "pipeline_execution.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s: %(message)s",
)

# Hardcode the master list of target companies and their board tokens
TARGET_COMPANIES = {
    "Anthropic": "anthropic",
    "ScaleAI": "scaleai",
    "Databricks": "databricks",
}


def setup_database():
    """
    Connect to SQLite within the output folder and ensure the schema exists.
    """
    # Route the database file into the output directory
    db_path = os.path.join(OUTPUT_DIR, "semiconductor_jobs.db")

    # Connect to the database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create the table using the exact schema we designed
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            company_name TEXT,
            job_title TEXT,
            job_category TEXT,
            seniority_level TEXT,
            location TEXT,
            job_url TEXT,
            first_seen_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn, cursor


def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Semiconductor Hiring Velocity Pipeline"
    )
    parser.add_argument(
        "--companies",
        type=str,
        help="Comma-separated list of companies to scrape (e.g., Anthropic,ScaleAI)",
    )

    # Default the raw output path to sit inside the new output directory
    default_raw_path = os.path.join(OUTPUT_DIR, "raw_jobs.jsonl")
    parser.add_argument(
        "--raw_output",
        type=str,
        default=default_raw_path,
        help="Path to save the raw scraped JSONL file",
    )

    args = parser.parse_args()

    # Determine which companies to process
    targets = TARGET_COMPANIES
    if args.companies:
        user_list = [c.strip() for c in args.companies.split(",")]
        # Filter the master list based on user input
        targets = {k: v for k, v in TARGET_COMPANIES.items() if k in user_list}

    # ==========================================
    # PHASE 1: EXTRACTION (Scrape to Bronze Layer)
    # ==========================================
    logging.info(f"Start extraction for {len(targets)} companies.")

    # Open the raw JSONL file for writing
    with open(args.raw_output, "w", encoding="utf-8") as raw_file:
        for company, token in targets.items():
            try:
                # Call the scraper module
                scraped_jobs = scrape_greenhouse_board(company, token)

                # Precheck the returned object
                if not scraped_jobs:
                    logging.warning(f"No jobs returned for {company}. Skip.")
                    continue

                # Write each raw job to the JSONL checkpoint file
                for job in scraped_jobs:
                    raw_file.write(json.dumps(job) + "\n")

            except Exception as e:
                logging.error(f"Critical Scraper Failure for {company}: {e}")
                continue  # Catch exception and continue the loop

    # ==========================================
    # PHASE 2 & 3: TRANSFORMATION & DB UPSERT
    # ==========================================
    logging.info("Start transformation and database load.")
    conn, cursor = setup_database()

    success_count = 0

    # Read from the JSONL checkpoint file
    try:
        with open(args.raw_output, "r", encoding="utf-8") as raw_file:
            for line in raw_file:
                try:
                    # Load the raw job dict
                    raw_job = json.loads(line.strip())

                    # Call the transformer module (Claude)
                    clean_job = transform_job_data(raw_job)

                    # Precheck the returned LLM object
                    if not clean_job:
                        continue

                    # Generate the unique hash ID from the clean URL
                    clean_url = clean_job.get("job_url", "").split("?")[0]
                    job_id = hashlib.sha256(clean_url.encode("utf-8")).hexdigest()

                    # Upsert into the database
                    cursor.execute(
                        """
                        INSERT INTO jobs (
                            job_id, company_name, job_title, job_category, 
                            seniority_level, location, job_url
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(job_id) DO UPDATE SET 
                            last_updated_at = CURRENT_TIMESTAMP;
                    """,
                        (
                            job_id,
                            clean_job.get("company_name"),
                            clean_job.get("job_title"),
                            clean_job.get("job_category"),
                            clean_job.get("seniority_level"),
                            clean_job.get("location"),
                            clean_url,
                        ),
                    )
                    success_count += 1

                except Exception as e:
                    logging.error(f"Failed to process and load a row: {e}")
                    continue
    except FileNotFoundError:
        logging.error(
            f"Raw output file {args.raw_output} not found. Scraper may have failed completely."
        )

    # Commit the entire batch transaction and close
    conn.commit()
    conn.close()
    logging.info(
        f"Pipeline complete. Successfully loaded/updated {success_count} jobs."
    )


if __name__ == "__main__":
    main()

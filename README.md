# Overview

This repository contains a complete Data-as-a-Service (DaaS) backend pipeline designed to capture alternative financial data. It tracks the hiring velocity of major AI and Semiconductor companies (e.g., Anthropic, ScaleAI) to identify operational shifts before they hit quarterly earnings reports.

## Architecture

The pipeline executes a daily ETL process:

Extract: Pulls live job postings using the undocumented Greenhouse JSON API, bypassing UI/CSS scraper blockers.

Transform: Passes raw job descriptions to an Anthropic LLM (Claude Haiku 4.5) with strict JSON guardrails to normalize unstructured data into a standardized taxonomy.

Load: Utilizes a deduplication algorithm (URL hashing) to upsert data into a local SQLite database, tracking time-series velocity without duplicate rows.

Visualize: Generates actionable, aggregated dashboards using Matplotlib.

![alt text](image.png)

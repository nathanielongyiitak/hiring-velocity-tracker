import requests
import logging

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def scrape_greenhouse_board(company_name, board_token):
    """
    Extract job data using the public Greenhouse JSON API instead of HTML scraping.
    """
    jobs_list = []
    
    # Target the official Greenhouse public API endpoint
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
    
    try:
        # Fetch the JSON payload
        response = requests.get(api_url, timeout=10)
        response.raise_for_status() 
        
        # Parse the JSON directly
        data = response.json()
        
        # Extract the jobs array
        jobs = data.get('jobs', [])
        
        for job in jobs:
            # Map the JSON keys to our pipeline's expected format
            jobs_list.append({
                "company_name": company_name,
                "job_title": job.get('title', 'Unknown'),
                "job_url": job.get('absolute_url', 'N/A'),
                # We can also grab the location for free here
                "location": job.get('location', {}).get('name', 'N/A')
            })
                
        logging.info(f"Successfully extracted {len(jobs_list)} jobs from {company_name} API.")
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to access API for {company_name} ({board_token}): {e}")
        
    return jobs_list
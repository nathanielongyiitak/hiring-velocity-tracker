import os
import json
import logging
import anthropic
from dotenv import load_dotenv

# Configure the logger for this specific module
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

# Load the environment variables from the .env file
load_dotenv()

# Retrieve the API key from the environment
api_key = os.environ.get("ANTHROPIC_API_KEY")

# Check if the key was successfully loaded to prevent silent failures
if not api_key:
    raise ValueError("ANTHROPIC_API_KEY is missing. Check your .env file.")

# Initialize the Anthropic client with the explicit API key
client = anthropic.Anthropic(api_key=api_key)

# Set the fixed prompt string
SYSTEM_PROMPT = """
Process the data and provide a job category for it, category choices: Integrated Circuit (IC) Design Engineer, Semiconductor Processing and Manufacturing Engineer, AI Hardware Architecture & Systems Engineer, Advanced Packaging and Test Engineer, Electronic Design Automation (EDA) Software Engineer, AI Infrastructure Operations & Data Center Engineer, Supply Chain management & Procurement Specialists, Machine Learning Infrastructure Engineer (MLOps), Others. 

In the end return me a json object containing: company_name, job_title, job_category, seniority_level (e.g., Junior, Senior, Lead), and location. Put "N/A" for any of the field if not applicable. 

ONLY output the JSON object in your response, no other chatty text.
"""

def transform_job_data(scraped_data: dict) -> dict:
    """
    Take the raw scraped dictionary, pass it to Claude, 
    and return a clean, standardized Python dictionary.
    """
    try:
        # Format the input data into a clean string for the LLM
        user_input = f"""
        Raw Job Data:
        Company: {scraped_data.get('company_name', 'Unknown')}
        Title: {scraped_data.get('job_title', 'Unknown')}
        Description: {scraped_data.get('job_description', 'No description provided.')}
        """

        # Make the call to the Anthropic API using the current Haiku 4.5 model
        response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=500,
            temperature=0.1, 
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": user_input}
            ]
        )
        
        # Extract the raw text returned by Claude
        raw_text = response.content[0].text.strip()

        # Implement a fail-safe to extract only the JSON object
        json_start = raw_text.find('{')
        json_end = raw_text.rfind('}') + 1
        
        if json_start != -1 and json_end != 0:
            clean_json_string = raw_text[json_start:json_end]
        else:
            raise ValueError("No JSON object found in LLM response.")

        # Convert the string back into a Python dictionary
        structured_data = json.loads(clean_json_string)
        
        # Add the original URL back into the dictionary
        structured_data['job_url'] = scraped_data.get('job_url', 'N/A')

        return structured_data

    except Exception as e:
        logging.error(f"Failed transformation for {scraped_data.get('job_title')}: {e}")
        return None
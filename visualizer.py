import sqlite3
import matplotlib.pyplot as plt
from collections import defaultdict
import os

# Set the path to the database
DB_PATH = os.path.join("output", "semiconductor_jobs.db")

def visualize_hiring_velocity():
    """
    Query the database for time-series data and plot a multi-line chart.
    """
    if not os.path.exists(DB_PATH):
        print("Database not found. Please run main.py first.")
        return

    # Connect to the SQLite database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Execute a single optimized SQL query using STRFTIME
    # '%Y-%m' groups by Year and Month. (Use '%Y-%W' for weekly grouping)
    cursor.execute("""
        SELECT 
            STRFTIME('%Y-%m', first_seen_at) AS posting_month,
            job_category,
            COUNT(job_id) as new_roles
        FROM jobs
        GROUP BY posting_month, job_category
        ORDER BY posting_month ASC
    """)
    
    data = cursor.fetchall()
    conn.close()

    if not data:
        print("No jobs found in the database.")
        return

    # Initialize data structures to pivot the flat SQL rows into lines
    timeline_x = set()
    category_lines = defaultdict(dict)

    # Process the SQL rows
    for posting_month, job_category, new_roles in data:
        timeline_x.add(posting_month)
        category_lines[job_category][posting_month] = new_roles

    # Sort the X-axis chronologically
    sorted_timeline = sorted(list(timeline_x))

    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(14, 8))

    # Loop through each category and plot its line
    for category, time_data in category_lines.items():
        # Fill in 0 for months where a category had no new postings
        y_values = [time_data.get(month, 0) for month in sorted_timeline]
        
        # Plot the line with markers for individual data points
        ax.plot(sorted_timeline, y_values, marker='o', linewidth=2, label=category)

    # Format the chart aesthetics
    ax.set_xlabel('Timeline (Year-Month)', fontsize=12, fontweight='bold')
    ax.set_ylabel('New Open Roles', fontsize=12, fontweight='bold')
    ax.set_title('Semiconductor & AI Hiring Velocity Over Time', fontsize=16, fontweight='bold')
    
    # Add a grid for easier reading of the data points
    ax.grid(True, linestyle='--', alpha=0.6)
    
    # Place the legend outside the plot area so it doesn't cover the lines
    ax.legend(title="Job Categories", bbox_to_anchor=(1.05, 1), loc='upper left')

    # Remove top and right borders
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    # Adjust layout to accommodate the external legend
    plt.tight_layout()

    # Display the dashboard
    plt.show()

if __name__ == "__main__":
    visualize_hiring_velocity()
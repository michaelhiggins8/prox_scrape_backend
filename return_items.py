from fastapi import APIRouter
from pydantic import BaseModel
from stores.target import fetch_target_results
from stores.wallmart import get_walmart_items
from stores.Kroger import get_kroger_items
import asyncio
import psycopg2
import psycopg2.extras
import os
from dotenv import load_dotenv

load_dotenv(override=True)

def get_db_connection():
    """Create and return a database connection using DATABASE_URL from environment."""
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        # Fallback: construct URL manually if .env parsing fails with special characters
        database_url = "postgresql://postgres:$Cville2016$@db.yhyaslxqzwqptknmybqa.supabase.co:5432/postgres"
    return psycopg2.connect(database_url)

def insert_items_to_db(items):
    """
    Efficiently bulk insert items into the flyer_deals table.
    Maps item fields to database columns:
    - source -> retailer
    - zip_code -> zip_code
    - title -> product_name
    - price -> product_price
    """
    if not items:
        return

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Prepare data for bulk insert
            records = [
                (
                    item['source'],
                    item['zip_code'],
                    item['title'],
                    item['price']
                )
                for item in items
            ]

            # Use execute_values for efficient bulk insert
            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO flyer_deals (retailer, zip_code, product_name, product_price) VALUES %s",
                records
            )
        conn.commit()
    finally:
        conn.close()

router = APIRouter()

class SearchRequest(BaseModel):
    query: str
    zip_code: str = "10001"

@router.post("/return-items")
async def return_items(request: SearchRequest):
    """
    POST endpoint that fetches items from Target, Walmart, and Kroger stores
    and returns them as a combined JSON response.
    """


    # Run all async functions concurrently
    results = await asyncio.gather(
        fetch_target_results(request.query, request.zip_code),
        get_walmart_items(request.query, request.zip_code),
        get_kroger_items(request.query, request.zip_code),
        return_exceptions=True
    )

    # Handle results and exceptions
    target_results = results[0] if not isinstance(results[0], Exception) else []
    walmart_results = results[1] if not isinstance(results[1], Exception) else []
    kroger_results = results[2] if not isinstance(results[2], Exception) else []

    # Print failures
    if isinstance(results[0], Exception):
        print("Target failed")
    if isinstance(results[1], Exception):
        print("Walmart failed")
    if isinstance(results[2], Exception):
        print("Kroger failed")

    # Combine the results
    combined_results = target_results + walmart_results + kroger_results

    # Insert items to database
    try:
        insert_items_to_db(combined_results)
    except Exception as e:
        print(f"Failed to insert items to database: {e}")
        # Continue with response even if database insertion fails

    return {"items": combined_results}

import aiohttp
import asyncio
import os
import json
from dotenv import load_dotenv

load_dotenv(override=True)

async def fetch_target_results(query: str, zip_code: str = "10001"):
    payload = {
        "source": "target_search",
        "query": query,
        "parse": True,
        "render": "html",
        "delivery_zip": zip_code,
        "fulfillment_type": "same_day_delivery",
    }

    auth = aiohttp.BasicAuth(os.getenv("USERNAME"), os.getenv("PASSWORD"))

    async with aiohttp.ClientSession(auth=auth) as session:
        async with session.post("https://realtime.oxylabs.io/v1/queries", json=payload) as response:
            data = await response.json()

    # Drill into the nested structure safely
    products = data.get("results", [])[0].get("content", {}).get("results", {}).get("organic", [])

    simplified = []
    for item in products:
        simplified.append({
            "source": "target",
            "category" :query,
            "title": item.get("title"),
            "price": item.get("price_data", {}).get("price"),
            "image": item.get("url"),
            "zip_code": zip_code
        })

    return simplified


# Example usage
async def main():
    results = await fetch_target_results("milk", "10001")
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    asyncio.run(main())

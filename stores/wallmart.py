import os
import aiohttp
import asyncio
from dotenv import load_dotenv

load_dotenv(override=True)

async def get_walmart_items(query: str, zip_code: str = "10001"):
    url = "https://realtime.oxylabs.io/v1/queries"
    payload = {
        "source": "walmart_search",
        "query": query,
        "parse": True,
        "delivery_zip": zip_code,
    }

    auth = aiohttp.BasicAuth(os.getenv("USERNAME"), os.getenv("PASSWORD"))

    async with aiohttp.ClientSession(auth=auth) as session:
        async with session.post(url, json=payload) as response:
            data = await response.json()

    try:
        results = data["results"][0]["content"]["results"]
    except (KeyError, IndexError):
        return []

    items = []
    for item in results:
        try:
            title = item["general"]["title"]
            price = item["price"]["price"]
            image = item["general"]["image"]
            items.append({"source": "walmart", "category" :query, "title": title, "price": price, "image": image, "zip_code": zip_code})
        except KeyError:
            continue

    return items


# Example usage
if __name__ == "__main__":
    async def main():
        products = await get_walmart_items("milk", "10001")
        for p in products[:5]:
            print(p)

    asyncio.run(main())

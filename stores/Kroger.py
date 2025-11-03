import aiohttp
import asyncio
import json
import os
import re
from dotenv import load_dotenv

from .kroger_data import kroger_data

load_dotenv(override=True)


async def get_kroger_items(query: str, zip_code: str = "10001"):
    # Structure payload.
    payload = {
        "source": "kroger_search",
        "query": query,
        "store_id": kroger_data[zip_code],
    }

    auth = aiohttp.BasicAuth(os.getenv("USERNAME"), os.getenv("PASSWORD"))

    async with aiohttp.ClientSession(auth=auth) as session:
        async with session.post("https://realtime.oxylabs.io/v1/queries", json=payload) as response:
            resp_json = await response.json()

    # ---- structure-specific parser for Kroger search HTML from Oxylabs ----
    def parse_products_from_kroger_html(html: str) -> list[dict]:
        items = []

        # Split by product-card blocks
        blocks = list(re.finditer(r'data-testid="product-card-(\d+)"', html))
        for i, m in enumerate(blocks):
            start = m.start()
            end = blocks[i+1].start() if i + 1 < len(blocks) else len(html)
            chunk = html[start:end]

            # Title: from aria-label on the same product-card tag
            title_m = re.search(r'aria-label="([^"]+)"', chunk)
            title = title_m.group(1).strip() if title_m else None

            # Price: first $N.NN inside this block
            price_m = re.search(r'\$\s*\d[\d.,]*', chunk)
            if price_m:
                price_str = price_m.group(0).replace(' ', '').replace('$', '')
                price = float(price_str) if price_str else None
            else:
                price = None

            # Image: prefer a real URL; skip clear 1x1 gif placeholders
            img = None
            # <img src="...">
            img_m = re.search(r'<img[^>]+src="([^"]+)"', chunk)
            if img_m:
                cand = img_m.group(1)
                if not cand.startswith("data:image/gif"):  # ignore 1x1 placeholders
                    img = cand

            # <source srcset="..."> inside <picture> (sometimes used)
            if not img:
                srcset_m = re.search(r'<source[^>]+srcset="([^"]+)"', chunk)
                if srcset_m:
                    # If multiple, take the first URL before a space or comma
                    img = srcset_m.group(1).split(",")[0].split()[0]

            # Fallback: data-src / data-srcset
            if not img:
                data_src_m = re.search(r'data-src(?:set)?="([^"]+)"', chunk)
                if data_src_m:
                    img = data_src_m.group(1).split(",")[0].split()[0]

            items.append({
                "source": "kroger",
                "category": query,
                "title": title,
                "price": price,
                "image": img,
                "zip_code": zip_code
            })

        return items

    # Pull the HTML string out of the Oxylabs JSON shape and parse it
    content = resp_json.get("results", [{}])[0].get("content", "")
    html = content if isinstance(content, str) else json.dumps(content)

    products = parse_products_from_kroger_html(html)
    return products


# Example usage
async def main():
    products = await get_kroger_items("milk", "22980")
    print(products)

if __name__ == "__main__":
    asyncio.run(main())

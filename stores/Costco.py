import requests
from pprint import pprint


# Structure payload.
payload = {
    'source': 'costco_search',
    'query': 'tv'
}

# Get response.
response = requests.request(
    'POST',
    'https://realtime.oxylabs.io/v1/queries',
    auth=('michael_wWNd0', 'EpqKt6aE8=XVu7Q'),
    json=payload,
    timeout=300
)

# Instead of response with job status and results url, this will return the
# JSON response with the result.
pprint(response.json())
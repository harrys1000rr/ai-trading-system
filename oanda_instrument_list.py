import os
import requests


ACCOUNT_ID = "101-004-22347481-001"

# Better: export OANDA_API_KEY="your_api_key_here"
OANDA_API_KEY = os.getenv(
    "OANDA_API_KEY",
    "3a1f69cca5696819218509b1b0a289cd-70b8d76f167bf1243299a62268610636"
)

# Use practice URL unless this is a live account
BASE_URL = "https://api-fxpractice.oanda.com"
# For live accounts use:
# BASE_URL = "https://api-fxtrade.oanda.com"


def get_oanda_instruments(account_id: str, api_key: str, instruments=None):
    url = f"{BASE_URL}/v3/accounts/{account_id}/instruments"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    params = {}
    if instruments:
        params["instruments"] = ",".join(instruments)

    response = requests.get(url, headers=headers, params=params, timeout=20)

    if response.status_code != 200:
        print("Request failed")
        print("Status:", response.status_code)
        print("Response:", response.text)
        return None

    return response.json()


if __name__ == "__main__":
    data = get_oanda_instruments(ACCOUNT_ID, OANDA_API_KEY)

    if data:
        instruments = data.get("instruments", [])

        print(f"Found {len(instruments)} instruments:\n")

        for inst in instruments:
            name = inst.get("name")
            display_name = inst.get("displayName")
            instrument_type = inst.get("type")
            margin_rate = inst.get("marginRate")

            print(f"{name:15} | {display_name:25} | {instrument_type:10} | Margin: {margin_rate}")
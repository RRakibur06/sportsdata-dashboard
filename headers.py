import asyncio
import httpx
from playwright.async_api import async_playwright

BASE_URL = "https://1xbetbd.com/service-api/LiveFeed"

async def get_fresh_headers():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        # Go to a page that triggers the API call in the browser
        await page.goto("https://1xbetbd.com/en/live/cricket", wait_until="networkidle")

        # Grab cookies
        cookies = await context.cookies()
        cookie_header = "; ".join([f"{c['name']}={c['value']}" for c in cookies])

        # Grab X-Hd token from JS context or network requests
        # If it's in localStorage:
        x_hd = await page.evaluate("() => localStorage.getItem('x-hd')")

        await browser.close()

    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "en-US,en;q=0.9,bn;q=0.8",
        "Content-Type": "application/json",
        "Cookie": cookie_header,
        "Is-Srv": "false",
        "Referer": "https://1xbetbd.com/en/live/cricket",
        "Sec-Ch-Ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Google Chrome\";v=\"140\"",
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": "\"Windows\"",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
        "X-App-N": "__BETTING_APP__",
        "X-Hd": x_hd,
        "X-Requested-With": "XMLHttpRequest",
        "X-Svc-Source": "__BETTING_APP__"
    }
    return headers
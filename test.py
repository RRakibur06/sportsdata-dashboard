from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import httpx
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
# from headers import get_fresh_headers
import asyncio
import httpx
from playwright.async_api import async_playwright


app = FastAPI(title="Sports Betting Dashboard", version="1.0.0")

# Configuration
# BASE_URL = "https://1xbet.com/LineFeed"
# BASE_URL = "https://1xbetbd.com/service-api/LiveFeed"
BASE_URL = "https://tepowue7.xyz/service-api/LineFeed"
DEFAULT_PARAMS = {
    "lng": "en",
    "tf": "2200000", 
    "tz": "6",
    "country": "19",
    "virtualSports": "true",
    "gr": "925"
}

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://1xbetbd.com/",
    "X-Requested-With": "XMLHttpRequest"
}


class SportsDataService:
    # def __init__(self):
        # Create one persistent async client with browser headers
        # self.client = httpx.AsyncClient(
        #     timeout=30.0,
        #     headers={
        #         "Accept": "application/json, text/plain, */*",
        #         "Accept-Encoding": "gzip, deflate, br, zstd",
        #         "Accept-Language": "en-US,en;q=0.9,bn;q=0.8",
        #         "Content-Type": "application/json",
        #         "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
        #         "Accept": "application/json, text/javascript, */*; q=0.01",
        #         "Accept-Language": "en-US,en;q=0.9",
        #         "Referer": "https://1xbetbd.com/",
        #         "X-Requested-With": "XMLHttpRequest"
        #     }
        # )

        # headers = get_fresh_headers()
        # self.client = httpx.AsyncClient(
        #     timeout=30.0,
        #     headers=headers
        # )
    def __init__(self):
        self.client = None

    async def _capture_browser_headers(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            captured_headers = None

            async def capture_request(route, request):
                nonlocal captured_headers
                if "Get1x2_VZip" in request.url:
                    captured_headers = dict(request.headers)
                    print("✅ Captured headers from:", request.url)
                await route.continue_()

            await context.route("**/*", capture_request)

            await page.goto("https://1xbetbd.com/en/live/cricket", wait_until="networkidle")

            # Wait up to 10 seconds for the API call
            for _ in range(100):
                if captured_headers:
                    break
                await asyncio.sleep(0.1)

            await browser.close()

        if not captured_headers:
            raise RuntimeError("Could not capture headers from browser request.")

        # Remove HTTP/2 pseudo-headers that httpx can't send
        for h in [":authority", ":method", ":path", ":scheme"]:
            captured_headers.pop(h, None)

        return captured_headers

    async def init_client(self):
        headers = await self._capture_browser_headers()
        self.client = httpx.AsyncClient(headers=headers)

    async def get_live_events(self, sport_id: int = 66, count: int = 50):
        if not self.client:
            raise RuntimeError("HTTP client not initialized. Call init_client() first.")

        params = {
            "sports": str(sport_id),
            "count": str(count),
            "lng": "en",
            "tf": "2200000",
            "tz": "6",
            "mode": "4",
            "country": "19",
            "getEmpty": "true",
            "virtualSports": "true",
            "gr": "925"
        }
        try:
            response = await self.client.get(f"{BASE_URL}/Get1x2_VZip", params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=f"Upstream returned {e.response.status_code}: {e.response.text}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error fetching live events: {str(e)}")


    # async def get_live_events(self, sport_id: int = 66, count: int = 50) -> Dict[str, Any]:
    #     """Fetch live events from Get1x2_VZip API"""
    #     url = f"{BASE_URL}/Get1x2_VZip"
    #     params = {
    #         "sports": str(sport_id),
    #         "count": str(count),
    #         "lng": "en",
    #         "tf": "2200000",
    #         "tz": "6",
    #         "mode": "4",
    #         "country": "19",
    #         "getEmpty": "true",
    #         "virtualSports": "true",
    #         "gr": "925"
    #     }
    #     try:
    #         response = await self.client.get(url, params=params)
    #         response.raise_for_status()
    #         return response.json()
    #     except Exception as e:
    #         raise HTTPException(status_code=500, detail=f"Error fetching live events: {str(e)}")
        # try:
        #     response = await self.client.get(url, params=params)
        #     response.raise_for_status()
        #     return response.json()
        # except httpx.HTTPStatusError as e:
        #     raise HTTPException(
        #         status_code=e.response.status_code,
        #         detail=f"Upstream returned {e.response.status_code}: {e.response.text}"
        #     )
        # except httpx.RequestError as e:
        #     raise HTTPException(
        #         status_code=500,
        #         detail=f"Request error: {repr(e)}"
        #     )
        # except Exception as e:
        #     raise HTTPException(
        #         status_code=500,
        #         detail=f"Unexpected error: {repr(e)}"
        #     )

    async def get_sports_categories(self, sport_id: int) -> Dict[str, Any]:
        url = f"{BASE_URL}/GetSportsShortZip"
        params = {
            "sports": str(sport_id),
            **DEFAULT_PARAMS,
            "groupChamps": "true"
        }
        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error fetching sports categories: {str(e)}")
    
    async def get_combined_data(self, sport_id: int = 66) -> Dict[str, Any]:
        try:
            sports_task = self.get_sports_categories(sport_id)
            events_task = self.get_live_events(sport_id)
            sports_data, events_data = await asyncio.gather(sports_task, events_task)

            sport_info = self._process_sports_data(sports_data, sport_id)
            live_events = self._process_events_data(events_data)

            combined = {
                "sport_info": sport_info,
                "live_events": live_events,
                "summary": {
                    "total_sports": len(sports_data.get("Value", [])),
                    "live_events_count": len(events_data.get("Value", [])),
                    "total_events_available": sport_info.get("total_events_available", 0),
                    "total_competitions": sport_info.get("total_competitions", 0),
                    "last_updated": datetime.now().isoformat()
                },
                "details": {
                    # For the Live Events card
                    "live_events": [
                        {
                            "title": f'{e["team1"]["name"]} vs {e["team2"]["name"]}',
                            "league": e.get("league"),
                            "odds": e.get("odds"),
                            "start_time": e.get("start_time"),
                            "live_betting": e.get("live_betting", False),
                            "status": e.get("status")
                        }
                        for e in live_events
                    ],
                    # For the Total Sports card (names and IDs of sports in the feed)
                    "sports": [
                        {
                            "id": s.get("I"),
                            "name": s.get("N") or s.get("SN") or f'ID {s.get("I")}',
                            "events": s.get("C", 0),
                            "competitions": s.get("CC", 0)
                        }
                        for s in sports_data.get("Value", [])
                    ],
                    # For Available Events (list a sample of competitions/leagues if present)
                    # Many 1x APIs flatten leagues into sports; when available, we show names.
                    "available_events": [
                        {
                            "sport_id": sport_id,
                            "sport_name": sport_info.get("target_sport", {}).get("name"),
                            "events_count": sport_info.get("total_events_available", 0)
                        }
                    ],
                    # For Competitions (league-like aggregates if the feed exposes them)
                    "competitions": [
                        {
                            "sport_id": sport_id,
                            "sport_name": sport_info.get("target_sport", {}).get("name"),
                            "competitions_count": sport_info.get("total_competitions", 0)
                        }
                    ]
                }
            }
            return combined
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error combining data: {str(e)}")

    def _process_sports_data(self, data: Dict[str, Any], target_sport_id: int) -> Dict[str, Any]:
        sports = data.get("Value", []) or []
        target_sport_raw = next((s for s in sports if s.get("I") == target_sport_id), None)

        # Names: try "N" (name), fall back to "SN" (short name), else "Sport <id>"
        def name_of(s):
            return (s.get("N") or s.get("SN") or f'Sport {s.get("I")}')

        popular_sports = [s for s in sports if s.get("CID") == 1]
        secondary_sports = [s for s in sports if s.get("CID") == 2]

        total_events_available = sum(s.get("C", 0) for s in sports)
        total_competitions = sum(s.get("CC", 0) for s in sports)

        target_struct = None
        if target_sport_raw:
            target_struct = {
                "id": target_sport_raw.get("I"),
                "name": name_of(target_sport_raw),
                "events": target_sport_raw.get("C", 0),
                "competitions": target_sport_raw.get("CC", 0)
            }

        return {
            "target_sport": target_struct,
            "popular_sports": [
                {"id": s.get("I"), "name": name_of(s), "events": s.get("C", 0)} for s in popular_sports[:10]
            ],
            "secondary_sports": [
                {"id": s.get("I"), "name": name_of(s), "events": s.get("C", 0)} for s in secondary_sports[:10]
            ],
            "total_events_available": total_events_available,
            "total_competitions": total_competitions
        }

    def _process_events_data(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        events = data.get("Value", []) or []
        processed = []

        for event in events:
            odds = event.get("E", []) or []
            main_odds = {"home": None, "draw": None, "away": None}
            for odd in odds:
                if odd.get("G") == 1:  # main market
                    if odd.get("T") == 1:
                        main_odds["home"] = odd.get("C")
                    elif odd.get("T") == 2:
                        main_odds["draw"] = odd.get("C")
                    elif odd.get("T") == 3:
                        main_odds["away"] = odd.get("C")

            wp = event.get("WP", {}) or {}
            start_time = None
            if event.get("S"):
                try:
                    start_time = datetime.fromtimestamp(event["S"]).isoformat()
                except Exception:
                    pass

            processed.append({
                "event_id": event.get("I"),
                "league": event.get("L"),
                "team1": {"name": event.get("O1"), "country": event.get("O1C")},
                "team2": {"name": event.get("O2"), "country": event.get("O2C")},
                "odds": main_odds,
                "start_time": start_time,
                "venue": (event.get("MIO") or {}).get("Loc"),
                "status": event.get("SS"),
                "win_probabilities": {
                    "team1": wp.get("P1"),
                    "draw": wp.get("PX"),
                    "team2": wp.get("P2")
                },
                "match_format": (event.get("MIO") or {}).get("MaF"),
                "tournament_stage": (event.get("MIO") or {}).get("TSt")
            })

        return processed

# Initialize service
sports_service = SportsDataService()

@app.get("/")
async def dashboard():
    """Serve the HTML dashboard"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sports Betting Dashboard</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; }
            .container { max-width: 1200px; margin: auto; padding: 20px; }
            .header { background: #673ab7; color: white; padding: 20px; border-radius: 8px; }
            .controls { margin-top: 10px; }
            select, button { padding: 8px 12px; border-radius: 4px; border: none; }
            button { background: #4caf50; color: white; cursor: pointer; }
            button:hover { background: #45a049; }
            .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin: 20px 0; }
            .stat-card { background: white; padding: 15px; border-radius: 6px; text-align: center; cursor: pointer; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
            .stat-number { font-size: 1.8em; font-weight: bold; color: #673ab7; }
            .events-grid { display: grid; gap: 10px; }
            .event-card { background: white; padding: 15px; border-radius: 6px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); cursor: pointer; }
            .teams { display: flex; justify-content: space-between; font-weight: bold; }
            .odds { margin-top: 8px; font-size: 0.9em; }
            /* Modal */
            .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,0.5); display: none; align-items: center; justify-content: center; z-index: 999; }
            .modal { background: white; padding: 20px; border-radius: 8px; width: min(600px, 90%); max-height: 80vh; overflow-y: auto; }
            .modal-header { display: flex; justify-content: space-between; align-items: center; }
            .modal-title { font-size: 1.2em; font-weight: bold; }
            .modal-close { background: #ccc; border: none; padding: 5px 10px; cursor: pointer; border-radius: 4px; }


            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; color: #333; }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; border-radius: 10px; margin-bottom: 2rem; }
            .header-top { display: flex; gap: 1rem; align-items: center; justify-content: space-between; flex-wrap: wrap; }
            .controls { display: flex; gap: 0.75rem; align-items: center; }
            select, button.refresh-btn { padding: 0.6rem 0.9rem; border-radius: 6px; border: none; }
            .refresh-btn { background: #667eea; color: white; cursor: pointer; }
            .refresh-btn:hover { background: #5a6fd8; }
            .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
            .stat-card { background: white; padding: 1.25rem; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); text-align: center; cursor: pointer; transition: transform 0.15s ease, box-shadow 0.15s ease; }
            .stat-card:hover { transform: translateY(-2px); box-shadow: 0 6px 18px rgba(0,0,0,0.12); }
            .stat-number { font-size: 2rem; font-weight: bold; color: #667eea; }
            .events-grid { display: grid; gap: 1rem; }
            .event-card { background: white; border-radius: 8px; padding: 1.25rem; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .teams { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; }
            .team { text-align: center; flex: 1; }
            .team-name { font-weight: bold; font-size: 1.05rem; }
            .vs { font-size: 1.3rem; color: #666; margin: 0 1rem; }
            .odds { display: flex; gap: 0.6rem; margin-top: 0.6rem; }
            .odd { flex: 1; background: #f8f9fa; padding: 0.45rem; border-radius: 4px; text-align: center; border: 2px solid transparent; }
            .live-indicator { display: inline-block; background: #28a745; color: white; padding: 0.15rem 0.5rem; border-radius: 12px; font-size: 0.8rem; margin-left: 0.5rem; }
            .loading { text-align: center; padding: 2rem; }
            .error { background: #f8d7da; color: #721c24; padding: 1rem; border-radius: 4px; margin: 1rem 0; }
            /* Modal */
            .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,0.5); display: none; align-items: center; justify-content: center; z-index: 999; }
            .modal { background: white; width: min(800px, 92vw); max-height: 80vh; overflow: auto; border-radius: 10px; padding: 1rem 1.25rem; }
            .modal-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.75rem; }
            .modal-title { font-size: 1.1rem; font-weight: 600; }
            .modal-close { background: #eee; border: none; border-radius: 6px; padding: 0.4rem 0.6rem; cursor: pointer; }
            .list { display: grid; gap: 0.5rem; }
            .list-item { padding: 0.6rem; border: 1px solid #eee; border-radius: 6px; display: flex; justify-content: space-between; align-items: center; }
            .muted { color: #666; font-size: 0.9rem; }

        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Sports Betting Dashboard</h1>
                <div class="controls">
                    <label for="sportFilter">Sport:</label>
                    <select id="sportFilter">
                        <option value="1">Football</option>
                        <option value="66">Cricket</option>
                        <option value="4">Tennis</option>
                        <option value="3">Basketball</option>
                        <option value="2">Ice Hockey</option>
                        <option value="10">Table Tennis</option>
                        <option value="6">Volleyball</option>
                        <option value="9">Boxing</option>
                        <option value="5">Baseball</option>
                        <option value="13">American Football</option>
                    </select>
                    <button onclick="loadData()">Refresh</button>
                </div>
            </div>

            <div id="content"><p>Loading...</p></div>
        </div>

        <!-- Modal -->
        <div id="modalBackdrop" class="modal-backdrop">
            <div class="modal">
                <div class="modal-header">
                    <div id="modalTitle" class="modal-title">Details</div>
                    <button class="modal-close" onclick="closeModal()">Close</button>
                </div>
                <div id="modalBody"></div>
            </div>
        </div>

        <script>
            let currentData = null;

            async function loadData() {
                const sportId = document.getElementById('sportFilter').value || 66;
                document.getElementById('content').innerHTML = '<p>Loading...</p>';
                const res = await fetch(`/api/dashboard-data?sport_id=${sportId}`);
                const data = await res.json();
                currentData = data;
                renderDashboard(data);
            }

            function renderDashboard(data) {
                const { summary, sport_info, live_events } = data;
                let html = `
                    <div class="stats-grid">
                        <div class="stat-card" onclick="openDetails('live_events')">
                            <div class="stat-number">${summary.live_events_count}</div>
                            <div>Live Events</div>
                        </div>
                        <div class="stat-card" onclick="openDetails('sports')">
                            <div class="stat-number">${summary.total_sports}</div>
                            <div>Total Sports</div>
                        </div>
                        <div class="stat-card" onclick="openDetails('available_events')">
                            <div class="stat-number">${sport_info.total_events_available}</div>
                            <div>Available Events</div>
                        </div>
                        <div class="stat-card" onclick="openDetails('competitions')">
                            <div class="stat-number">${sport_info.total_competitions}</div>
                            <div>Competitions</div>
                        </div>
                    </div>
                    <h2>Live ${sport_info?.target_sport?.name || 'Events'}</h2>
                    <div class="events-grid">
                        ${live_events.map(ev => `
                            <div class="event-card" onclick="openMatchDetails(${ev.event_id})">
                                <div class="teams">
                                    <span>${ev.team1.name || '-'}</span>
                                    <span>VS</span>
                                    <span>${ev.team2.name || '-'}</span>
                                </div>
                                <div>${ev.league || ''}</div>
                                <div class="odds">
                                    Home: ${ev.odds.home || '-'} |
                                    Draw: ${ev.odds.draw || '-'} |
                                    Away: ${ev.odds.away || '-'}
                                </div>
                            </div>
                        `).join('')}
                    </div>
                `;
                document.getElementById('content').innerHTML = html;
            }

            function openDetails(type) {
                if (!currentData) return;
                const details = currentData.details?.[type] || [];
                const modalTitle = document.getElementById('modalTitle');
                const modalBody = document.getElementById('modalBody');

                // Title
                const titles = {
                    live_events: 'Live Events',
                    sports: 'Sports',
                    available_events: 'Available Events',
                    competitions: 'Competitions'
                };
                modalTitle.textContent = titles[type] || 'Details';

                // Body
                if (type === 'live_events') {
                    modalBody.innerHTML = details.length ? details.map(item => `
                        <div class="list-item">
                            <div>
                                <div><strong>${item.title}</strong></div>
                                <div class="muted">${item.league || ''}</div>
                            </div>
                            <div class="muted">
                                ${item.odds?.home ? 'H: ' + item.odds.home : ''}
                                ${item.odds?.draw ? ' • D: ' + item.odds.draw : ''}
                                ${item.odds?.away ? ' • A: ' + item.odds.away : ''}
                            </div>
                        </div>
                    `).join('') : '<div class="muted">No live events.</div>';
                } else if (type === 'sports') {
                    modalBody.innerHTML = details.length ? details.map(s => `
                        <div class="list-item">
                            <div><strong>${s.name}</strong></div>
                            <div class="muted">ID: ${s.id} • Events: ${s.events} • Comps: ${s.competitions}</div>
                        </div>
                    `).join('') : '<div class="muted">No sports found.</div>';
                } else {
                    // available_events / competitions
                    modalBody.innerHTML = details.length ? details.map(r => `
                        <div class="list-item">
                            <div><strong>${r.sport_name || 'Selected sport'}</strong></div>
                            <div class="muted">
                                ${r.events_count !== undefined ? ('Events: ' + r.events_count) : ''}
                                ${r.competitions_count !== undefined ? (' • Comps: ' + r.competitions_count) : ''}
                            </div>
                        </div>
                    `).join('') : '<div class="muted">No data available.</div>';
                }

                document.getElementById('modalBackdrop').style.display = 'flex';
            }

            function openMatchDetails(eventId) {
                if (!currentData) return;
                const match = currentData.live_events.find(ev => ev.event_id === eventId);
                if (!match) return;
                document.getElementById('modalTitle').textContent =
                    `${match.team1.name} vs ${match.team2.name}`;
                document.getElementById('modalBody').innerHTML = `
                    <div><strong>League:</strong> ${match.league || '-'}</div>
                    <div><strong>Venue:</strong> ${match.venue || '-'}</div>
                    <div><strong>Start Time:</strong> ${match.start_time ? new Date(match.start_time).toLocaleString() : '-'}</div>
                    <div><strong>Status:</strong> ${match.status || '-'}</div>
                    <div><strong>Odds:</strong> Home: ${match.odds.home || '-'}, Draw: ${match.odds.draw || '-'}, Away: ${match.odds.away || '-'}</div>
                    ${match.win_probabilities ? `<div><strong>Win Probabilities:</strong> Home: ${match.win_probabilities.team1 || '-'}%, Draw: ${match.win_probabilities.draw || '-'}%, Away: ${match.win_probabilities.team2 || '-'}%</div>` : ''}
                    ${match.match_format ? `<div><strong>Format:</strong> ${match.match_format}</div>` : ''}
                    ${match.tournament_stage ? `<div><strong>Stage:</strong> ${match.tournament_stage}</div>` : ''}
                `;
                document.getElementById('modalBackdrop').style.display = 'flex';
            }

            function closeModal() {
                document.getElementById('modalBackdrop').style.display = 'none';
            }

            loadData();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.on_event("startup")
async def startup_event():
    await sports_service.init_client()

@app.get("/api/dashboard-data")
async def get_dashboard_data(sport_id: int = 66):
    return await sports_service.get_combined_data(sport_id)

@app.get("/api/sports")
async def get_sports():
    """Get all sports categories"""
    return await sports_service.get_sports_categories()

@app.get("/api/events/{sport_id}")
async def get_events(sport_id: int, count: int = 50):
    """Get live events for a specific sport"""
    return await sports_service.get_live_events(sport_id, count)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
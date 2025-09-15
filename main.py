from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import httpx
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

app = FastAPI(title="Sports Betting Dashboard", version="1.0.0")

# Configuration
BASE_URL = "https://1xbetbd.com/LineFeed"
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
    #     self.client = httpx.AsyncClient(timeout=30.0)
    
    # async def get_sports_categories(self) -> Dict[str, Any]:
    #     """Fetch sports categories from GetSportsShortZip API"""
    #     url = f"{BASE_URL}/GetSportsShortZip"
    #     params = {
    #         "sports": "66",
    #         **DEFAULT_PARAMS,
    #         "groupChamps": "true"
    #     }
        
    #     try:
    #         response = await self.client.get(url, params=params)
    #         response.raise_for_status()
    #         return response.json()
    #     except Exception as e:
    #         raise HTTPException(status_code=500, detail=f"Error fetching sports categories: {str(e)}")
    
    # # async def get_live_events(self, sport_id: int = 66, count: int = 50) -> Dict[str, Any]:
    # #     """Fetch live events from Get1x2_VZip API"""
    # #     url = f"{BASE_URL}/Get1x2_VZip"
    # #     params = {
    # #         "sports": str(sport_id),
    # #         "count": str(count),
    # #         "mode": "4",
    # #         "getEmpty": "true",
    # #         **DEFAULT_PARAMS
    # #     }
        
    # #     try:
    # #         response = await self.client.get(url, params=params)
    # #         response.raise_for_status()
    # #         return response.json()
    # #     except Exception as e:
    # #         raise HTTPException(status_code=500, detail=f"Error fetching live events: {str(e)}")

    # async def get_live_events(self, sport_id: int = 66, count: int = 50) -> Dict[str, Any]:
    #     """Fetch live events from Get1x2_VZip API"""
    #     url = f"{BASE_URL}/Get1x2_VZip"
    #     params = {
    #         "sports": str(sport_id),
    #         "count": str(count),
    #         "mode": "4",
    #         "getEmpty": "true",
    #         **DEFAULT_PARAMS
    #     }

    #     try:
    #         response = await self.client.get(url, params=params, headers=BROWSER_HEADERS)
    #         response.raise_for_status()
    #         return response.json()
    #     except Exception as e:
    #         raise HTTPException(status_code=500, detail=f"Error fetching live events: {str(e)}")

    def __init__(self):
        # Create one persistent async client with browser headers
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://1xbetbd.com/",
                "X-Requested-With": "XMLHttpRequest"
            }
        )

    async def get_sports_categories(self) -> Dict[str, Any]:
        """Fetch sports categories from GetSportsShortZip API"""
        url = f"{BASE_URL}/GetSportsShortZip"
        params = {
            "sports": "66",
            **DEFAULT_PARAMS,
            "groupChamps": "true"
        }
        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error fetching sports categories: {str(e)}")

    async def get_live_events(self, sport_id: int = 66, count: int = 50) -> Dict[str, Any]:
        """Fetch live events from Get1x2_VZip API"""
        url = f"{BASE_URL}/Get1x2_VZip"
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
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error fetching live events: {str(e)}")


    
    async def get_combined_data(self, sport_id: int = 66) -> Dict[str, Any]:
        """Combine data from both APIs"""
        try:
            # Fetch data from both APIs concurrently
            sports_task = self.get_sports_categories()
            events_task = self.get_live_events(sport_id)
            
            sports_data, events_data = await asyncio.gather(sports_task, events_task)
            
            # Process and combine data
            combined = {
                "sport_info": self._process_sports_data(sports_data, sport_id),
                "live_events": self._process_events_data(events_data),
                "summary": {
                    "total_sports": len(sports_data.get("Value", [])),
                    "live_events_count": len(events_data.get("Value", [])),
                    "last_updated": datetime.now().isoformat()
                }
            }
            
            return combined
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error combining data: {str(e)}")
    
    def _process_sports_data(self, data: Dict[str, Any], target_sport_id: int) -> Dict[str, Any]:
        """Process sports categories data"""
        sports = data.get("Value", [])
        
        # Find the target sport
        target_sport = None
        for sport in sports:
            if sport.get("I") == target_sport_id:
                target_sport = sport
                break
        
        # Categorize sports
        popular_sports = [s for s in sports if s.get("CID") == 1]
        secondary_sports = [s for s in sports if s.get("CID") == 2]
        
        return {
            "target_sport": target_sport,
            "popular_sports": popular_sports[:10],  # Top 10
            "secondary_sports": secondary_sports[:10],  # Top 10
            "total_events_available": sum(s.get("C", 0) for s in sports),
            "total_competitions": sum(s.get("CC", 0) for s in sports)
        }
    
    def _process_events_data(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process live events data"""
        events = data.get("Value", [])
        processed_events = []
        
        for event in events:
            # Extract betting odds
            odds = event.get("E", [])
            main_odds = {"home": None, "draw": None, "away": None}
            
            for odd in odds:
                if odd.get("G") == 1:  # Main market
                    if odd.get("T") == 1:
                        main_odds["home"] = odd.get("C")
                    elif odd.get("T") == 2:
                        main_odds["draw"] = odd.get("C")
                    elif odd.get("T") == 3:
                        main_odds["away"] = odd.get("C")
            
            # Extract win probabilities
            wp = event.get("WP", {})
            
            # Convert timestamp
            start_time = None
            if event.get("S"):
                try:
                    start_time = datetime.fromtimestamp(event.get("S")).isoformat()
                except:
                    start_time = None
            
            processed_event = {
                "event_id": event.get("I"),
                "event_number": event.get("N"),
                "league": event.get("L"),
                "team1": {
                    "name": event.get("O1"),
                    "country": event.get("O1C"),
                    "logo": event.get("O1IMG", [None])[0]
                },
                "team2": {
                    "name": event.get("O2"), 
                    "country": event.get("O2C"),
                    "logo": event.get("O2IMG", [None])[0]
                },
                "odds": main_odds,
                "win_probabilities": {
                    "team1": wp.get("P1"),
                    "team2": wp.get("P2"),
                    "draw": wp.get("PX")
                },
                "start_time": start_time,
                "venue": event.get("MIO", {}).get("Loc"),
                "match_format": event.get("MIO", {}).get("MaF"),
                "tournament_stage": event.get("MIO", {}).get("TSt"),
                "live_betting": event.get("HL", False),
                "in_game": event.get("IG", False),
                "status": event.get("SS")
            }
            
            processed_events.append(processed_event)
        
        return processed_events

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
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #f5f5f5;
                color: #333;
            }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            .header { 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 2rem;
                border-radius: 10px;
                margin-bottom: 2rem;
                text-align: center;
            }
            .stats-grid { 
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 1rem;
                margin-bottom: 2rem;
            }
            .stat-card {
                background: white;
                padding: 1.5rem;
                border-radius: 8px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                text-align: center;
            }
            .stat-number { font-size: 2rem; font-weight: bold; color: #667eea; }
            .events-grid { 
                display: grid;
                gap: 1rem;
            }
            .event-card {
                background: white;
                border-radius: 8px;
                padding: 1.5rem;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                transition: transform 0.2s;
            }
            .event-card:hover { transform: translateY(-2px); }
            .teams { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
            .team { text-align: center; flex: 1; }
            .team-name { font-weight: bold; font-size: 1.1rem; }
            .vs { font-size: 1.5rem; color: #666; margin: 0 1rem; }
            .odds { display: flex; gap: 1rem; margin-top: 1rem; }
            .odd { 
                flex: 1;
                background: #f8f9fa;
                padding: 0.5rem;
                border-radius: 4px;
                text-align: center;
                border: 2px solid transparent;
            }
            .odd.best { border-color: #28a745; background: #d4edda; }
            .match-info { 
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 0.5rem;
                margin-top: 1rem;
                font-size: 0.9rem;
                color: #666;
            }
            .live-indicator {
                display: inline-block;
                background: #28a745;
                color: white;
                padding: 0.2rem 0.5rem;
                border-radius: 12px;
                font-size: 0.8rem;
                margin-left: 0.5rem;
            }
            .loading { text-align: center; padding: 2rem; }
            .error { 
                background: #f8d7da;
                color: #721c24;
                padding: 1rem;
                border-radius: 4px;
                margin: 1rem 0;
            }
            .refresh-btn {
                background: #667eea;
                color: white;
                border: none;
                padding: 0.7rem 1.5rem;
                border-radius: 5px;
                cursor: pointer;
                font-size: 1rem;
                margin: 1rem 0;
            }
            .refresh-btn:hover { background: #5a6fd8; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🏏 Sports Betting Dashboard</h1>
                <p>Real-time sports data and betting odds</p>
                <button class="refresh-btn" onclick="loadData()">🔄 Refresh Data</button>
            </div>
            
            <div id="content">
                <div class="loading">Loading dashboard data...</div>
            </div>
        </div>

        <script>
            async function loadData() {
                const content = document.getElementById('content');
                content.innerHTML = '<div class="loading">Loading dashboard data...</div>';
                
                try {
                    const response = await fetch('/api/dashboard-data?sport_id=66');
                    const data = await response.json();
                    
                    if (!response.ok) {
                        throw new Error(data.detail || 'Failed to load data');
                    }
                    
                    renderDashboard(data);
                } catch (error) {
                    content.innerHTML = `
                        <div class="error">
                            <h3>Error loading data</h3>
                            <p>${error.message}</p>
                        </div>
                    `;
                }
            }
            
            function renderDashboard(data) {
                const { sport_info, live_events, summary } = data;
                
                const html = `
                    <div class="stats-grid">
                        <div class="stat-card">
                            <div class="stat-number">${summary.live_events_count}</div>
                            <div>Live Events</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number">${summary.total_sports}</div>
                            <div>Total Sports</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number">${sport_info.total_events_available}</div>
                            <div>Available Events</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number">${sport_info.total_competitions}</div>
                            <div>Competitions</div>
                        </div>
                    </div>
                    
                    <h2>🏏 Live Cricket Events</h2>
                    <div class="events-grid">
                        ${live_events.map(event => `
                            <div class="event-card">
                                <div class="teams">
                                    <div class="team">
                                        <div class="team-name">${event.team1.name}</div>
                                        ${event.win_probabilities.team1 ? `<div style="color: #666;">${Math.round(event.win_probabilities.team1 * 100)}%</div>` : ''}
                                    </div>
                                    <div class="vs">VS</div>
                                    <div class="team">
                                        <div class="team-name">${event.team2.name}</div>
                                        ${event.win_probabilities.team2 ? `<div style="color: #666;">${Math.round(event.win_probabilities.team2 * 100)}%</div>` : ''}
                                    </div>
                                </div>
                                
                                <div><strong>${event.league}</strong>
                                    ${event.live_betting ? '<span class="live-indicator">LIVE</span>' : ''}
                                </div>
                                
                                ${event.odds.home || event.odds.away ? `
                                    <div class="odds">
                                        ${event.odds.home ? `<div class="odd">Home: ${event.odds.home}</div>` : ''}
                                        ${event.odds.draw ? `<div class="odd">Draw: ${event.odds.draw}</div>` : ''}
                                        ${event.odds.away ? `<div class="odd">Away: ${event.odds.away}</div>` : ''}
                                    </div>
                                ` : ''}
                                
                                <div class="match-info">
                                    ${event.venue ? `<div>📍 ${event.venue}</div>` : ''}
                                    ${event.match_format ? `<div>🏏 ${event.match_format}</div>` : ''}
                                    ${event.tournament_stage ? `<div>🏆 ${event.tournament_stage}</div>` : ''}
                                    ${event.start_time ? `<div>⏰ ${new Date(event.start_time).toLocaleString()}</div>` : ''}
                                </div>
                            </div>
                        `).join('')}
                    </div>
                    
                    <div style="margin-top: 2rem; text-align: center; color: #666;">
                        Last updated: ${new Date(summary.last_updated).toLocaleString()}
                    </div>
                `;
                
                document.getElementById('content').innerHTML = html;
            }
            
            // Load data on page load
            loadData();
            
            // Auto-refresh every 300 seconds
            setInterval(loadData, 300000);
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/api/dashboard-data")
async def get_dashboard_data(sport_id: int = 66):
    """API endpoint to get combined dashboard data"""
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
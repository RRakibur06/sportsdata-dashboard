#!/usr/bin/env python3
"""
Mostbet-style API Data Fetcher and HTML Generator
Fetches sports betting data and creates a simple HTML display
"""

import requests
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import time

class MostbetDataFetcher:
    def __init__(self, line_categories=None, limit=20):
        """
        Initialize the data fetcher
        
        Args:
            line_categories (list): List of line categories to fetch
                                   1=Football, 2=Tennis, 3=Basketball, etc.
                                   If None, defaults to [1] (Football)
            limit (int): Maximum number of matches to fetch
        """
        self.base_url = "https://8unx689.com/api/v3/user/line/list"
        
        # Set default line categories if none provided
        if line_categories is None:
            line_categories = [1]  # Default to Football
        
        # Build params with dynamic line categories
        self.params = {
            "ss": "all",  # Site section 
            "l": str(limit),    # Limit
            "ltr": "0"    # Line type restriction
        }
        
        # Add line categories dynamically
        for category in line_categories:
            self.params[f"lc[{category}]"] = str(category)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://8unx689.com/',
            'Origin': 'https://8unx689.com'
        })

    def fetch_data(self) -> Optional[Dict[str, Any]]:
        """Fetch data from the API"""
        try:
            response = self.session.get(self.base_url, params=self.params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            return None

    def process_live_matches(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract and process live matches"""
        live_matches = []
        
        if not data.get('lines_hierarchy'):
            return live_matches

        for line_type in data['lines_hierarchy']:
            if line_type.get('type') != 2:  # Skip non-live categories
                continue
                
            for category in line_type.get('line_category_dto_collection', []):
                for supercategory in category.get('line_supercategory_dto_collection', []):
                    for subcategory in supercategory.get('line_subcategory_dto_collection', []):
                        for line in subcategory.get('line_dto_collection', []):
                            match_data = self._extract_match_data(line, category, supercategory, subcategory)
                            if match_data:
                                live_matches.append(match_data)
        
        return live_matches

    def process_prematch_games(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract and process pre-match games"""
        prematch_games = []
        
        if not data.get('lines_hierarchy'):
            return prematch_games

        for line_type in data['lines_hierarchy']:
            if line_type.get('type') != 1:  # Skip non-prematch categories
                continue
                
            for category in line_type.get('line_category_dto_collection', []):
                for supercategory in category.get('line_supercategory_dto_collection', []):
                    for subcategory in supercategory.get('line_subcategory_dto_collection', []):
                        for line in subcategory.get('line_dto_collection', []):
                            match_data = self._extract_match_data(line, category, supercategory, subcategory)
                            if match_data:
                                prematch_games.append(match_data)
        
        return prematch_games

    def _extract_match_data(self, line: Dict[str, Any], category: Dict[str, Any], 
                           supercategory: Dict[str, Any], subcategory: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract relevant data from a match line"""
        match = line.get('match', {})
        if not match:
            return None

        # Extract odds
        odds = self._extract_odds(line.get('outcomes', []))
        
        # Format start time
        start_time = None
        if match.get('begin_at'):
            try:
                start_time = datetime.fromtimestamp(match['begin_at']).strftime('%Y-%m-%d %H:%M')
            except:
                pass

        # Extract live status
        stat = match.get('stat', {})
        live_info = None
        if stat.get('status'):
            live_info = {
                'status': stat.get('status', ''),
                'time': stat.get('time', 0),
                'score': stat.get('score', '-:-'),
                'match_time_extended': stat.get('match_time_extended', '')
            }

        return {
            'id': match.get('id'),
            'title': match.get('title', 'Unknown Match'),
            'team1': {
                'name': match.get('team1', {}).get('title', 'Team 1'),
                'logo': match.get('team1', {}).get('_image_name', '')
            },
            'team2': {
                'name': match.get('team2', {}).get('title', 'Team 2'), 
                'logo': match.get('team2', {}).get('_image_name', '')
            },
            'sport': category.get('title', 'Unknown Sport'),
            'country': supercategory.get('title', 'Unknown Country'),
            'league': subcategory.get('title', 'Unknown League'),
            'start_time': start_time,
            'odds': odds,
            'live_info': live_info,
            'other_outcomes': line.get('other_outcomes_qty', 0)
        }

    def _extract_odds(self, outcomes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract comprehensive betting odds from all available markets"""
        odds = {
            # Main markets
            'home': None, 'draw': None, 'away': None,
            
            # Total goals
            'total_over': None, 'total_under': None, 'total_value': None,
            
            # Handicap/Asian Handicap
            'handicap_home': None, 'handicap_away': None, 'handicap_value': None,
            
            # Double Chance
            'double_1x': None, 'double_12': None, 'double_x2': None,
            
            # Both Teams to Score
            'btts_yes': None, 'btts_no': None,
            
            # First Half markets
            'fh_home': None, 'fh_draw': None, 'fh_away': None,
            'fh_total_over': None, 'fh_total_under': None,
            
            # Correct Score (popular scores)
            'cs_1_0': None, 'cs_2_1': None, 'cs_0_0': None, 'cs_1_1': None,
            
            # Player markets (if available)
            'player_goal': None, 'player_assist': None,
            
            # Additional markets
            'clean_sheet_home': None, 'clean_sheet_away': None,
            'corners_over': None, 'corners_under': None,
            'cards_over': None, 'cards_under': None
        }
        
        # Process all outcomes
        for outcome in outcomes:
            alias = outcome.get('alias')
            odd_value = outcome.get('odd')
            group_alias = outcome.get('group_alias', '')
            outcome_title = outcome.get('outcome_title', '').lower()
            
            if not odd_value:
                continue
                
            # Main 1X2 market
            if alias == '1':
                odds['home'] = odd_value
            elif alias == 'x':
                odds['draw'] = odd_value
            elif alias == '2':
                odds['away'] = odd_value
            
            # Total markets
            elif alias == 'total_over':
                odds['total_over'] = odd_value
            elif alias == 'total_under':
                odds['total_under'] = odd_value
            elif alias == 'total_title':
                odds['total_value'] = outcome.get('title')
            
            # Handicap markets
            elif alias == 'fora_one':
                odds['handicap_home'] = odd_value
            elif alias == 'fora_two':
                odds['handicap_away'] = odd_value
            elif alias == 'fora_title':
                odds['handicap_value'] = outcome.get('title')
            
            # Double Chance markets
            elif '1x' in outcome_title or 'home or draw' in outcome_title:
                odds['double_1x'] = odd_value
            elif '12' in outcome_title or 'home or away' in outcome_title:
                odds['double_12'] = odd_value
            elif 'x2' in outcome_title or 'draw or away' in outcome_title:
                odds['double_x2'] = odd_value
            
            # Both Teams to Score
            elif 'both teams to score' in outcome_title:
                if 'yes' in outcome_title:
                    odds['btts_yes'] = odd_value
                elif 'no' in outcome_title:
                    odds['btts_no'] = odd_value
            
            # First Half markets
            elif 'first half' in outcome_title or '1st half' in outcome_title:
                if 'home' in outcome_title or alias == '1':
                    odds['fh_home'] = odd_value
                elif 'draw' in outcome_title or alias == 'x':
                    odds['fh_draw'] = odd_value
                elif 'away' in outcome_title or alias == '2':
                    odds['fh_away'] = odd_value
                elif 'over' in outcome_title:
                    odds['fh_total_over'] = odd_value
                elif 'under' in outcome_title:
                    odds['fh_total_under'] = odd_value
            
            # Correct Score markets
            elif 'correct score' in group_alias.lower() or 'exact score' in outcome_title:
                if '1:0' in outcome_title or '1-0' in outcome_title:
                    odds['cs_1_0'] = odd_value
                elif '2:1' in outcome_title or '2-1' in outcome_title:
                    odds['cs_2_1'] = odd_value
                elif '0:0' in outcome_title or '0-0' in outcome_title:
                    odds['cs_0_0'] = odd_value
                elif '1:1' in outcome_title or '1-1' in outcome_title:
                    odds['cs_1_1'] = odd_value
            
            # Player markets
            elif 'anytime scorer' in outcome_title or 'to score' in outcome_title:
                odds['player_goal'] = odd_value
            elif 'assist' in outcome_title:
                odds['player_assist'] = odd_value
            
            # Clean sheet markets
            elif 'clean sheet' in outcome_title:
                if 'home' in outcome_title:
                    odds['clean_sheet_home'] = odd_value
                elif 'away' in outcome_title:
                    odds['clean_sheet_away'] = odd_value
            
            # Corner markets
            elif 'corner' in outcome_title:
                if 'over' in outcome_title:
                    odds['corners_over'] = odd_value
                elif 'under' in outcome_title:
                    odds['corners_under'] = odd_value
            
            # Card markets
            elif 'card' in outcome_title or 'booking' in outcome_title:
                if 'over' in outcome_title:
                    odds['cards_over'] = odd_value
                elif 'under' in outcome_title:
                    odds['cards_under'] = odd_value
                
        return odds

    def generate_html(self, live_matches: List[Dict[str, Any]], 
                     prematch_games: List[Dict[str, Any]]) -> str:
        """Generate HTML display"""
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sports Betting Data Display</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #f5f7fa;
            color: #333;
            line-height: 1.6;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            border-radius: 10px;
            margin-bottom: 2rem;
            text-align: center;
        }}
        
        .section {{
            background: white;
            margin-bottom: 2rem;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        
        .section-header {{
            background: #667eea;
            color: white;
            padding: 1rem 1.5rem;
            font-size: 1.2rem;
            font-weight: bold;
            display: flex;
            align-items: center;
        }}
        
        .live-indicator {{
            display: inline-block;
            width: 8px;
            height: 8px;
            background: #ff4757;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse 1.5s infinite;
        }}
        
        @keyframes pulse {{
            0% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
            100% {{ opacity: 1; }}
        }}
        
        .match-card {{
            border-bottom: 1px solid #eee;
            padding: 1.5rem;
            transition: background 0.2s;
        }}
        
        .match-card:hover {{ background: #f8f9fa; }}
        .match-card:last-child {{ border-bottom: none; }}
        
        .match-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
        }}
        
        .teams {{
            display: flex;
            align-items: center;
            gap: 1rem;
            flex: 1;
        }}
        
        .team {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            min-width: 120px;
        }}
        
        .team-logo {{
            width: 24px;
            height: 24px;
            border-radius: 50%;
            object-fit: cover;
        }}
        
        .vs {{ 
            font-weight: bold; 
            color: #666;
            margin: 0 1rem;
        }}
        
        .match-info {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 0.5rem;
            margin: 1rem 0;
            font-size: 0.9rem;
            color: #666;
        }}
        
        .live-status {{
            background: #ff4757;
            color: white;
            padding: 0.3rem 0.6rem;
            border-radius: 15px;
            font-size: 0.8rem;
            font-weight: bold;
        }}
        
        .live-score {{
            font-size: 1.2rem;
            font-weight: bold;
            color: #2ed573;
        }}
        
        .odds-container {{
            display: flex;
            flex-direction: column;
            gap: 1rem;
            margin-top: 1rem;
        }}
        
        .odds-section {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            align-items: flex-start;
        }}
        
        .odds-section-title {{
            font-weight: bold;
            color: #667eea;
            margin-right: 1rem;
            min-width: 80px;
            font-size: 0.9rem;
            align-self: center;
        }}
        
        .main-odds {{ border-left: 3px solid #667eea; padding-left: 0.5rem; }}
        .total-odds {{ border-left: 3px solid #2ed573; padding-left: 0.5rem; }}
        .handicap-odds {{ border-left: 3px solid #ff6b6b; padding-left: 0.5rem; }}
        .double-odds {{ border-left: 3px solid #4ecdc4; padding-left: 0.5rem; }}
        .btts-odds {{ border-left: 3px solid #ffe66d; padding-left: 0.5rem; }}
        .fh-odds {{ border-left: 3px solid #ff9ff3; padding-left: 0.5rem; }}
        .cs-odds {{ border-left: 3px solid #54a0ff; padding-left: 0.5rem; }}
        
        .odd {{
            background: #f1f3f4;
            padding: 0.5rem 0.8rem;
            border-radius: 5px;
            text-align: center;
            min-width: 60px;
            border: 2px solid transparent;
            transition: all 0.2s;
        }}
        
        .odd:hover {{
            background: #e8f5e8;
            border-color: #4caf50;
        }}
        
        .odd-label {{
            font-size: 0.8rem;
            color: #666;
            margin-bottom: 0.2rem;
        }}
        
        .odd-value {{
            font-weight: bold;
            font-size: 1rem;
        }}
        
        .stats {{
            display: flex;
            justify-content: space-between;
            background: #f8f9fa;
            padding: 1rem;
            margin-top: 1rem;
            border-radius: 5px;
            font-size: 0.9rem;
        }}
        
        .no-data {{
            text-align: center;
            padding: 2rem;
            color: #666;
        }}
        
        .refresh-btn {{
            background: #667eea;
            color: white;
            border: none;
            padding: 0.7rem 1.5rem;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1rem;
            margin-bottom: 1rem;
        }}
        
        .refresh-btn:hover {{ background: #5a67d8; }}
        
        .timestamp {{
            text-align: center;
            color: #666;
            font-size: 0.9rem;
            margin-top: 1rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 Sports Betting Data Display</h1>
            <p>Live matches and upcoming games</p>
            <button class="refresh-btn" onclick="location.reload()">🔄 Refresh Data</button>
        </div>
        
        <div class="section">
            <div class="section-header">
                <span class="live-indicator"></span>
                LIVE MATCHES ({live_count})
            </div>
            <div class="matches-container">
                {live_matches_html}
            </div>
        </div>
        
        <div class="section">
            <div class="section-header">
                📅 UPCOMING MATCHES ({prematch_count})
            </div>
            <div class="matches-container">
                {prematch_matches_html}
            </div>
        </div>
        
        <div class="timestamp">
            Last updated: {timestamp}
        </div>
    </div>
</body>
</html>
"""

        # Generate match HTML
        live_html = self._generate_matches_html(live_matches, is_live=True)
        prematch_html = self._generate_matches_html(prematch_games, is_live=False)
        
        return html_template.format(
            live_count=len(live_matches),
            prematch_count=len(prematch_games),
            live_matches_html=live_html or '<div class="no-data">No live matches available</div>',
            prematch_matches_html=prematch_html or '<div class="no-data">No upcoming matches available</div>',
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

    def _generate_matches_html(self, matches: List[Dict[str, Any]], is_live: bool = False) -> str:
        """Generate HTML for matches list"""
        if not matches:
            return ""
        
        html = ""
        for match in matches:
            # Team logos
            team1_logo = f'<img class="team-logo" src="{match["team1"]["logo"]}" alt="Logo">' if match["team1"]["logo"] else "🏟️"
            team2_logo = f'<img class="team-logo" src="{match["team2"]["logo"]}" alt="Logo">' if match["team2"]["logo"] else "🏟️"
            
            # Live status
            live_status = ""
            live_score = ""
            if is_live and match.get('live_info'):
                live_info = match['live_info']
                live_status = f'<span class="live-status">{live_info["status"]} {live_info["match_time_extended"]}</span>'
                live_score = f'<div class="live-score">{live_info["score"]}</div>'
            
            # Start time for pre-match
            start_time = ""
            if not is_live and match.get('start_time'):
                start_time = f'<div>⏰ {match["start_time"]}</div>'
            
            # Odds HTML with expanded markets
            odds_html = ""
            odds = match.get('odds', {})
            
            # Group odds by category for better organization
            main_odds = ['home', 'draw', 'away']
            total_odds = ['total_over', 'total_under']
            handicap_odds = ['handicap_home', 'handicap_away']
            double_chance_odds = ['double_1x', 'double_12', 'double_x2']
            btts_odds = ['btts_yes', 'btts_no']
            first_half_odds = ['fh_home', 'fh_draw', 'fh_away']
            correct_score_odds = ['cs_1_0', 'cs_2_1', 'cs_0_0', 'cs_1_1']
            
            # Enhanced label mapping - moved outside the f-string
            def get_label(odd_type):
                labels = {
                    # Main markets
                    'home': 'Home', 'draw': 'Draw', 'away': 'Away',
                    
                    # Double Chance
                    'double_1x': '1X', 'double_12': '12', 'double_x2': 'X2',
                    
                    # Both Teams to Score
                    'btts_yes': 'BTTS Yes', 'btts_no': 'BTTS No',
                    
                    # First Half
                    'fh_home': '1H Home', 'fh_draw': '1H Draw', 'fh_away': '1H Away',
                    'fh_total_over': '1H Over', 'fh_total_under': '1H Under',
                    
                    # Correct Score
                    'cs_1_0': '1-0', 'cs_2_1': '2-1', 'cs_0_0': '0-0', 'cs_1_1': '1-1',
                    
                    # Additional markets
                    'clean_sheet_home': 'CS Home', 'clean_sheet_away': 'CS Away',
                    'corners_over': 'Corners O', 'corners_under': 'Corners U',
                    'cards_over': 'Cards O', 'cards_under': 'Cards U'
                }
                
                # Handle dynamic labels
                if odd_type == 'total_over':
                    total_val = odds.get('total_value', '')
                    return f'Over {total_val}' if total_val else 'Over'
                elif odd_type == 'total_under':
                    total_val = odds.get('total_value', '')
                    return f'Under {total_val}' if total_val else 'Under'
                elif odd_type == 'handicap_home':
                    hcp_val = odds.get('handicap_value', '')
                    return f'Home {hcp_val}' if hcp_val else 'Home'
                elif odd_type == 'handicap_away':
                    hcp_val = odds.get('handicap_value', '')
                    return f'Away {hcp_val}' if hcp_val else 'Away'
                
                return labels.get(odd_type, odd_type.replace('_', ' ').title())
            
            # Function to create odds sections
            def create_odds_section(title, odd_types, css_class=""):
                section_html = ""
                has_odds = any(odds.get(odd_type) for odd_type in odd_types)
                
                if has_odds:
                    section_html += f'<div class="odds-section {css_class}">'
                    if title:
                        section_html += f'<div class="odds-section-title">{title}</div>'
                    
                    for odd_type in odd_types:
                        odd_value = odds.get(odd_type)
                        if odd_value:
                            label = get_label(odd_type)
                            section_html += f'''
                                <div class="odd">
                                    <div class="odd-label">{label}</div>
                                    <div class="odd-value">{odd_value}</div>
                                </div>
                            '''
                    section_html += '</div>'
                
                return section_html
            
            # Build organized odds display
            odds_html += create_odds_section("Main", main_odds, "main-odds")
            odds_html += create_odds_section("Totals", total_odds, "total-odds")
            odds_html += create_odds_section("Handicap", handicap_odds, "handicap-odds")
            odds_html += create_odds_section("Double Chance", double_chance_odds, "double-odds")
            odds_html += create_odds_section("BTTS", btts_odds, "btts-odds")
            odds_html += create_odds_section("First Half", first_half_odds, "fh-odds")
            odds_html += create_odds_section("Correct Score", correct_score_odds, "cs-odds")
            
            html += f'''
                <div class="match-card">
                    <div class="match-header">
                        <div class="teams">
                            <div class="team">
                                {team1_logo}
                                <span>{match["team1"]["name"]}</span>
                            </div>
                            <span class="vs">VS</span>
                            <div class="team">
                                {team2_logo}
                                <span>{match["team2"]["name"]}</span>
                            </div>
                        </div>
                        {live_status}
                    </div>
                    
                    {live_score}
                    {start_time}
                    
                    <div class="match-info">
                        <div>🏆 {match["league"]}</div>
                        <div>🌍 {match["country"]}</div>
                        <div>⚽ {match["sport"]}</div>
                        <div>🎲 +{match["other_outcomes"]} more markets</div>
                    </div>
                    
                    <div class="odds-container">
                        {odds_html}
                    </div>
                </div>
            '''
        
        return html

    def save_html(self, html_content: str, filename: str = "sports_data.html"):
        """Save HTML content to file"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html_content)
            print(f"HTML saved to {filename}")
        except Exception as e:
            print(f"Error saving HTML: {e}")

    def run(self, line_categories=None, limit=20):
        """
        Main execution function with configurable parameters
        
        Args:
            line_categories (list): Override line categories for this run
            limit (int): Override limit for this run
        """
        # Update parameters if provided
        if line_categories:
            self.params = {key: value for key, value in self.params.items() 
                          if not key.startswith('lc[')}
            for category in line_categories:
                self.params[f"lc[{category}]"] = str(category)
        
        if limit != 20:
            self.params["l"] = str(limit)
        
        print(f"Fetching sports data for categories: {line_categories or 'default'}")
        print(f"Parameters: {self.params}")
        
        data = self.fetch_data()
        
        if not data:
            print("Failed to fetch data")
            return
        
        print("Processing data...")
        live_matches = self.process_live_matches(data)
        prematch_games = self.process_prematch_games(data)
        
        print(f"Found {len(live_matches)} live matches and {len(prematch_games)} pre-match games")
        
        print("Generating HTML...")
        html_content = self.generate_html(live_matches, prematch_games)
        
        print("Saving HTML file...")
        self.save_html(html_content)
        
        print("✅ Done! Open 'sports_data.html' in your browser")

if __name__ == "__main__":
    # Example usage with different configurations
    
    # Configuration 1: Multiple sports
    print("=== Configuration 1: Multiple Sports ===")
    fetcher1 = MostbetDataFetcher(line_categories=[1, 2, 3], limit=30)  # Football, Tennis, Basketball
    fetcher1.run()
    
    # Configuration 2: Just Football with more matches
    print("\n=== Configuration 2: Football Only ===")
    fetcher2 = MostbetDataFetcher(line_categories=[1], limit=50)  # Only Football
    fetcher2.save_html(fetcher2.generate_html(
        fetcher2.process_live_matches(fetcher2.fetch_data() or {}),
        fetcher2.process_prematch_games(fetcher2.fetch_data() or {})
    ), "football_only.html")
    
    # Configuration 3: All sports (if you know the category IDs)
    print("\n=== Configuration 3: Multiple Categories ===")
    fetcher3 = MostbetDataFetcher(line_categories=[1, 2, 3, 4, 5], limit=25)
    fetcher3.save_html(fetcher3.generate_html(
        fetcher3.process_live_matches(fetcher3.fetch_data() or {}),
        fetcher3.process_prematch_games(fetcher3.fetch_data() or {})
    ), "all_sports.html")
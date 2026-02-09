#!/usr/bin/env python3
"""
FSSP Database Reconciliation Script
Compares existing database against authoritative FSSP data.
Matches, merges, deduplicates, and normalizes records.
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from datetime import datetime, timezone
import uuid
import re
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent.parent / 'backend'
load_dotenv(ROOT_DIR / '.env')

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

# ============================================
# AUTHORITATIVE FSSP DATA (2025)
# Sources: fssp.com, apostolate directories
# ============================================

AUTHORITATIVE_FSSP_DATA = [
    # ARIZONA
    {
        "name": "St. Katharine Drexel Mission",
        "street": "820 N 9th Street",
        "city": "Phoenix",
        "state": "AZ",
        "zip_code": "85006",
        "latitude": 33.4606,
        "longitude": -112.0659,
        "phone": "(602) 354-2046",
        "mass_schedule": "Sun: 8:00 AM, 10:30 AM (High); Mon-Sat: 7:30 AM",
        "reliability": "High",
        "location_type": "Mission"
    },
    # CALIFORNIA
    {
        "name": "St. Stephen the First Martyr Church",
        "street": "1035 47th Avenue",
        "city": "Sacramento",
        "state": "CA",
        "zip_code": "95822",
        "latitude": 38.5349,
        "longitude": -121.4537,
        "phone": "(916) 455-5114",
        "website_url": "https://fsspnorcal.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:00 AM; First Fri: 6:30 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "St. Francis de Sales Oratory",
        "street": "1030 W Ventura Street",
        "city": "Camarillo",
        "state": "CA",
        "zip_code": "93010",
        "latitude": 34.2237,
        "longitude": -119.0383,
        "phone": "(805) 388-5200",
        "mass_schedule": "Sun: 7:30 AM (Low), 9:30 AM (High), 12:00 PM; Mon-Sat: 7:00 AM",
        "reliability": "High",
        "location_type": "Oratory"
    },
    {
        "name": "St. Victor Mission",
        "street": "855 N Fulton Street",
        "city": "Fresno",
        "state": "CA",
        "zip_code": "93728",
        "latitude": 36.7526,
        "longitude": -119.7989,
        "phone": "(559) 268-1803",
        "mass_schedule": "Sun: 9:00 AM (Low), 11:00 AM (High)",
        "reliability": "Medium",
        "location_type": "Mission"
    },
    {
        "name": "St. Thomas Aquinas Church",
        "street": "1501 S Atlantic Blvd",
        "city": "Los Angeles",
        "state": "CA",
        "zip_code": "90022",
        "latitude": 34.0226,
        "longitude": -118.1474,
        "phone": "(323) 264-2215",
        "mass_schedule": "Sun: 9:00 AM (Low), 11:00 AM (High); Mon-Sat: 7:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "San Diego FSSP Apostolate",
        "street": "4772 Felton Street",
        "city": "San Diego",
        "state": "CA",
        "zip_code": "92116",
        "latitude": 32.7584,
        "longitude": -117.1127,
        "phone": "(619) 280-1910",
        "mass_schedule": "Sun: 8:00 AM, 10:30 AM; Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Apostolate"
    },
    # COLORADO
    {
        "name": "Our Lady of Mt. Carmel Church",
        "street": "5612 S Hickory Street",
        "city": "Littleton",
        "state": "CO",
        "zip_code": "80120",
        "latitude": 39.5779,
        "longitude": -105.0216,
        "phone": "(303) 703-8538",
        "website_url": "https://olmclittleton.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:00 AM; First Fri: 6:30 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "Our Lady of Victory Chapel",
        "street": "2868 S Circle Drive",
        "city": "Colorado Springs",
        "state": "CO",
        "zip_code": "80906",
        "latitude": 38.8115,
        "longitude": -104.8259,
        "phone": "(719) 473-4100",
        "mass_schedule": "Sun: 9:00 AM (Low), 11:00 AM (High)",
        "reliability": "Medium",
        "location_type": "Chapel"
    },
    # CONNECTICUT
    {
        "name": "St. John Fisher Church",
        "street": "265 New Hope Street",
        "city": "Stamford",
        "state": "CT",
        "zip_code": "06906",
        "latitude": 41.0758,
        "longitude": -73.5293,
        "phone": "(203) 323-3928",
        "mass_schedule": "Sun: 9:00 AM (Low), 11:00 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # DISTRICT OF COLUMBIA
    {
        "name": "St. Mary Mother of God Church",
        "street": "727 5th Street NW",
        "city": "Washington",
        "state": "DC",
        "zip_code": "20001",
        "latitude": 38.9005,
        "longitude": -77.0192,
        "phone": "(202) 289-7771",
        "website_url": "https://stmarymothergoddc.org",
        "mass_schedule": "Sun: 7:30 AM (Low), 10:00 AM (High), 12:30 PM; Mon-Sat: 7:30 AM, 12:10 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # FLORIDA
    {
        "name": "Christ the King Church",
        "street": "305 N Orange Avenue",
        "city": "Sarasota",
        "state": "FL",
        "zip_code": "34236",
        "latitude": 27.3424,
        "longitude": -82.5364,
        "phone": "(941) 366-4210",
        "website_url": "https://christthekingsarasota.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "Latin Mass Community of South Florida",
        "street": "11300 SW 57th Avenue",
        "city": "Miami",
        "state": "FL",
        "zip_code": "33156",
        "latitude": 25.6927,
        "longitude": -80.3106,
        "phone": "(305) 665-3400",
        "website_url": "https://latinmassmiami.org",
        "mass_schedule": "Sun: 10:00 AM (Sung); Mon-Wed-Fri: 7:00 PM",
        "reliability": "Medium",
        "location_type": "Apostolate"
    },
    {
        "name": "Our Lady of Light Mission",
        "street": "19680 Cypress View Drive",
        "city": "Fort Myers",
        "state": "FL",
        "zip_code": "33967",
        "latitude": 26.5622,
        "longitude": -81.8663,
        "phone": "(239) 561-5700",
        "mass_schedule": "Sun: 9:00 AM, 11:30 AM",
        "reliability": "Medium",
        "location_type": "Mission"
    },
    # GEORGIA
    {
        "name": "Our Lady of the Holy Cross",
        "street": "6324 Riverdale Road",
        "city": "Mableton",
        "state": "GA",
        "zip_code": "30126",
        "latitude": 33.8112,
        "longitude": -84.5419,
        "phone": "(678) 720-0420",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # IDAHO
    {
        "name": "St. Joan of Arc Church",
        "street": "1107 E Poleline Avenue",
        "city": "Post Falls",
        "state": "ID",
        "zip_code": "83854",
        "latitude": 47.7168,
        "longitude": -116.9393,
        "phone": "(208) 457-8868",
        "website_url": "https://stjoanarc.org",
        "mass_schedule": "Sun: 7:30 AM (Low), 9:30 AM (High); Mon-Sat: 7:30 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # ILLINOIS
    {
        "name": "St. Joseph Church",
        "street": "500 Theodore Street",
        "city": "Rockdale",
        "state": "IL",
        "zip_code": "60436",
        "latitude": 41.5054,
        "longitude": -88.1139,
        "phone": "(815) 725-3140",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:30 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # INDIANA
    {
        "name": "Sacred Heart Church",
        "street": "63568 US Highway 31 South",
        "city": "South Bend",
        "state": "IN",
        "zip_code": "46614",
        "latitude": 41.6201,
        "longitude": -86.2520,
        "phone": "(574) 291-0570",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # KANSAS
    {
        "name": "St. Rose of Lima Church",
        "street": "4300 Mission Road",
        "city": "Kansas City",
        "state": "KS",
        "zip_code": "66205",
        "latitude": 39.0312,
        "longitude": -94.6220,
        "phone": "(913) 432-1414",
        "mass_schedule": "Sun: 9:00 AM (Low), 11:00 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # MARYLAND
    {
        "name": "St. Alphonsus Church",
        "street": "114 W Saratoga Street",
        "city": "Baltimore",
        "state": "MD",
        "zip_code": "21201",
        "latitude": 39.2912,
        "longitude": -76.6219,
        "phone": "(410) 685-6090",
        "website_url": "https://stalphonsusbaltimore.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:30 AM; First Fri: 6:30 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # MASSACHUSETTS
    {
        "name": "St. Clement Church",
        "street": "1105 Boylston Street",
        "city": "Boston",
        "state": "MA",
        "zip_code": "02215",
        "latitude": 42.3448,
        "longitude": -71.0949,
        "phone": "(617) 266-5150",
        "mass_schedule": "Sun: 8:00 AM (Low), 11:00 AM (High); Mon-Sat: 9:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # MINNESOTA
    {
        "name": "Church of All Saints",
        "street": "435 W 4th Street",
        "city": "Minneapolis",
        "state": "MN",
        "zip_code": "55401",
        "latitude": 44.9829,
        "longitude": -93.2772,
        "phone": "(612) 333-0127",
        "website_url": "https://fsspminneapolis.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 12:00 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # NEBRASKA
    {
        "name": "Our Lady of Guadalupe Seminary",
        "street": "7880 West Denton Road",
        "city": "Denton",
        "state": "NE",
        "zip_code": "68339",
        "latitude": 40.7213,
        "longitude": -96.8638,
        "phone": "(402) 797-7700",
        "website_url": "https://fsspnorthamerica.org",
        "mass_schedule": "Seminary Schedule - Sung Mass Daily",
        "reliability": "High",
        "location_type": "Seminary",
        "notes": "FSSP North American Headquarters and Seminary"
    },
    {
        "name": "St. Peter Church",
        "street": "625 S 37th Street",
        "city": "Omaha",
        "state": "NE",
        "zip_code": "68105",
        "latitude": 41.2530,
        "longitude": -95.9755,
        "phone": "(402) 346-4906",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:00 AM (High); Mon-Sat: 7:30 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # NEW HAMPSHIRE
    {
        "name": "St. Patrick Church",
        "street": "29 Spring Street",
        "city": "Nashua",
        "state": "NH",
        "zip_code": "03060",
        "latitude": 42.7573,
        "longitude": -71.4638,
        "phone": "(603) 886-3640",
        "website_url": "https://latinmassnashua.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # NEW JERSEY
    {
        "name": "Our Lady of Fatima Chapel",
        "street": "15 Newark Pompton Turnpike",
        "city": "Pequannock",
        "state": "NJ",
        "zip_code": "07440",
        "latitude": 40.9628,
        "longitude": -74.2931,
        "phone": "(973) 835-6661",
        "website_url": "https://olfchapel.org",
        "mass_schedule": "Sun: 7:30 AM (Low), 10:00 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Chapel"
    },
    # NORTH CAROLINA
    {
        "name": "St. Ann Church",
        "street": "3635 Park Road",
        "city": "Charlotte",
        "state": "NC",
        "zip_code": "28209",
        "latitude": 35.1878,
        "longitude": -80.8668,
        "phone": "(704) 523-4641",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # OHIO
    {
        "name": "Holy Family Church",
        "street": "4050 Denlinger Road",
        "city": "Dayton",
        "state": "OH",
        "zip_code": "45426",
        "latitude": 39.7911,
        "longitude": -84.2707,
        "phone": "(937) 275-3424",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # OKLAHOMA
    {
        "name": "Most Precious Blood Church",
        "street": "1419 S 64th East Avenue",
        "city": "Tulsa",
        "state": "OK",
        "zip_code": "74112",
        "latitude": 36.1385,
        "longitude": -95.9035,
        "phone": "(918) 832-4100",
        "website_url": "https://mpbptulsa.com",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # PENNSYLVANIA
    {
        "name": "FSSP North American Province",
        "street": "450 Venard Road",
        "city": "South Abington Township",
        "state": "PA",
        "zip_code": "18411",
        "latitude": 41.4882,
        "longitude": -75.6952,
        "phone": "(570) 842-4000",
        "website_url": "https://fssp.com",
        "mass_schedule": "House Chapel Schedule",
        "reliability": "High",
        "location_type": "Headquarters",
        "notes": "FSSP North American Provincial Headquarters"
    },
    {
        "name": "Our Lady of Peace Church",
        "street": "2600 Moosic Road",
        "city": "Scranton",
        "state": "PA",
        "zip_code": "18505",
        "latitude": 41.3929,
        "longitude": -75.6507,
        "phone": "(570) 344-1684",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "St. Mary Church",
        "street": "1230 4th Avenue",
        "city": "Altoona",
        "state": "PA",
        "zip_code": "16602",
        "latitude": 40.5019,
        "longitude": -78.3986,
        "phone": "(814) 944-0619",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:00 AM; First Fri: 6:30 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "St. Mary Church",
        "street": "121 E 4th Street",
        "city": "Conshohocken",
        "state": "PA",
        "zip_code": "19428",
        "latitude": 40.0760,
        "longitude": -75.3042,
        "phone": "(610) 828-0424",
        "website_url": "https://stmaryconshohocken.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # RHODE ISLAND
    {
        "name": "St. Mary's Church",
        "street": "538 Broadway",
        "city": "Providence",
        "state": "RI",
        "zip_code": "02909",
        "latitude": 41.8181,
        "longitude": -71.4358,
        "phone": "(401) 751-5934",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # SOUTH DAKOTA
    {
        "name": "Ss. Peter and Paul Mission",
        "street": "1301 Whitewood Road",
        "city": "Sturgis",
        "state": "SD",
        "zip_code": "57785",
        "latitude": 44.4056,
        "longitude": -103.5207,
        "phone": "(605) 347-2088",
        "website_url": "https://fssp-rapidcity.org",
        "mass_schedule": "Sun: 10:00 AM; First Sat: 10:00 AM",
        "reliability": "Medium",
        "location_type": "Mission"
    },
    # TEXAS
    {
        "name": "Mater Dei Latin Mass Parish",
        "street": "9550 Bauer Road",
        "city": "Irving",
        "state": "TX",
        "zip_code": "75061",
        "latitude": 32.8611,
        "longitude": -96.9833,
        "phone": "(972) 579-9200",
        "website_url": "https://materdeiparish.com",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:00 AM (Solemn), 12:00 PM; Mon-Sat: 7:00 AM, 12:10 PM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "St. Mary of the Assumption Church",
        "street": "509 W Magnolia Avenue",
        "city": "Fort Worth",
        "state": "TX",
        "zip_code": "76104",
        "latitude": 32.7384,
        "longitude": -97.3298,
        "phone": "(817) 923-3046",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:30 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "Corpus Christi FSSP Apostolate",
        "street": "622 Winnebago Street",
        "city": "Corpus Christi",
        "state": "TX",
        "zip_code": "78401",
        "latitude": 27.7965,
        "longitude": -97.4024,
        "phone": "(361) 883-4646",
        "website_url": "https://corpuschristifssp.com",
        "mass_schedule": "Sun: 10:00 AM; Wed: 6:00 PM",
        "reliability": "Medium",
        "location_type": "Apostolate"
    },
    {
        "name": "Holy Name of Jesus Church",
        "street": "1800 Federal Road",
        "city": "Houston",
        "state": "TX",
        "zip_code": "77015",
        "latitude": 29.7600,
        "longitude": -95.2092,
        "phone": "(713) 455-2164",
        "mass_schedule": "Sun: 9:00 AM (Low), 11:00 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # VIRGINIA
    {
        "name": "St. Joseph Church",
        "street": "828 Buford Road",
        "city": "Richmond",
        "state": "VA",
        "zip_code": "23235",
        "latitude": 37.5117,
        "longitude": -77.5236,
        "phone": "(804) 320-4932",
        "website_url": "https://stjosephrichmond.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High), 12:30 PM; Mon-Sat: 7:00 AM, 9:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "St. John the Baptist Church",
        "street": "120 W 14th Street",
        "city": "Front Royal",
        "state": "VA",
        "zip_code": "22630",
        "latitude": 38.9151,
        "longitude": -78.1950,
        "phone": "(540) 636-9162",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 7:30 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    {
        "name": "St. Benedict Church",
        "street": "3401 Taylor Road",
        "city": "Chesapeake",
        "state": "VA",
        "zip_code": "23321",
        "latitude": 36.7601,
        "longitude": -76.3536,
        "phone": "(757) 488-2553",
        "website_url": "https://stbenedictsparish.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
    # WASHINGTON
    {
        "name": "North American Martyrs Parish",
        "street": "8115 238th St SW",
        "city": "Edmonds",
        "state": "WA",
        "zip_code": "98026",
        "latitude": 47.8121,
        "longitude": -122.3374,
        "phone": "(425) 778-0821",
        "website_url": "https://northamericanmartyrs.org",
        "mass_schedule": "Sun: 8:00 AM (Low), 10:30 AM (High); Mon-Sat: 8:00 AM",
        "reliability": "High",
        "location_type": "Parish"
    },
]

# ============================================
# HELPER FUNCTIONS
# ============================================

def normalize_address(addr):
    """Normalize address for matching"""
    if not addr:
        return ""
    addr = addr.lower().strip()
    # Standard abbreviations
    replacements = [
        (r'\bst\b', 'street'), (r'\bst\.\b', 'street'),
        (r'\bave\b', 'avenue'), (r'\bave\.\b', 'avenue'),
        (r'\brd\b', 'road'), (r'\brd\.\b', 'road'),
        (r'\bdr\b', 'drive'), (r'\bdr\.\b', 'drive'),
        (r'\bblvd\b', 'boulevard'), (r'\bblvd\.\b', 'boulevard'),
        (r'\bln\b', 'lane'), (r'\bln\.\b', 'lane'),
        (r'\bct\b', 'court'), (r'\bct\.\b', 'court'),
        (r'\bn\b', 'north'), (r'\bn\.\b', 'north'),
        (r'\bs\b', 'south'), (r'\bs\.\b', 'south'),
        (r'\be\b', 'east'), (r'\be\.\b', 'east'),
        (r'\bw\b', 'west'), (r'\bw\.\b', 'west'),
        (r'\bnw\b', 'northwest'), (r'\bne\b', 'northeast'),
        (r'\bsw\b', 'southwest'), (r'\bse\b', 'southeast'),
    ]
    for pattern, repl in replacements:
        addr = re.sub(pattern, repl, addr)
    # Remove extra spaces
    addr = re.sub(r'\s+', ' ', addr)
    return addr

def normalize_name(name):
    """Normalize parish name for matching"""
    if not name:
        return ""
    name = name.lower().strip()
    # Normalize saint abbreviations
    name = re.sub(r'\bst\.\s*', 'saint ', name)
    name = re.sub(r'\bst\s+', 'saint ', name)
    name = re.sub(r'\bss\.\s*', 'saints ', name)
    name = re.sub(r'\bss\s+', 'saints ', name)
    name = re.sub(r"'s\b", '', name)  # Remove possessives
    name = re.sub(r'\s+', ' ', name)
    return name

def normalize_schedule(schedule):
    """Clean up mass schedule formatting"""
    if not schedule:
        return ""
    # Normalize time formats
    schedule = re.sub(r'(\d+)\.(\d+)\s*(am|pm|a\.m\.|p\.m\.)', r'\1:\2 \3', schedule, flags=re.I)
    schedule = re.sub(r'(\d+)\s*(am|pm|a\.m\.|p\.m\.)', r'\1:00 \2', schedule, flags=re.I)
    schedule = re.sub(r'a\.m\.', 'AM', schedule, flags=re.I)
    schedule = re.sub(r'p\.m\.', 'PM', schedule, flags=re.I)
    schedule = re.sub(r'\s*am\b', ' AM', schedule, flags=re.I)
    schedule = re.sub(r'\s*pm\b', ' PM', schedule, flags=re.I)
    # Clean up separators
    schedule = re.sub(r'\s*;\s*', '; ', schedule)
    schedule = re.sub(r'\s*,\s*', ', ', schedule)
    return schedule.strip()

def calculate_score(loc):
    """Calculate quality score for a location record"""
    score = 0
    if loc.get("street"): score += 20
    if loc.get("zip_code"): score += 10
    if loc.get("latitude") and loc.get("longitude"): score += 25
    if loc.get("phone"): score += 10
    if loc.get("website_url"): score += 10
    if loc.get("mass_schedule") and len(loc.get("mass_schedule", "")) > 10: score += 25
    return score

async def reconcile_fssp():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    report = {
        "records_updated": 0,
        "records_created": 0,
        "duplicates_removed": 0,
        "records_merged": 0,
        "geocode_corrections": 0,
        "manual_review": []
    }
    
    print("=" * 70)
    print("FSSP DATABASE RECONCILIATION")
    print("=" * 70)
    
    # Get existing FSSP records
    existing_fssp = await db.mass_locations.find({
        "affiliation": {"$regex": "FSSP", "$options": "i"}
    }).to_list(500)
    
    print(f"\nExisting FSSP records: {len(existing_fssp)}")
    print(f"Authoritative records: {len(AUTHORITATIVE_FSSP_DATA)}")
    
    # Build index of existing records
    existing_by_address = {}
    existing_by_name = {}
    
    for loc in existing_fssp:
        norm_addr = normalize_address(loc.get("street", "") + " " + loc.get("city", ""))
        norm_name = normalize_name(loc.get("name", ""))
        city_state = f"{loc.get('city', '').lower()}_{loc.get('state', '').lower()}"
        
        if norm_addr:
            existing_by_address[norm_addr] = loc
        if norm_name:
            key = f"{norm_name}_{city_state}"
            existing_by_name[key] = loc
    
    # Track processed IDs to find duplicates
    processed_ids = set()
    
    print("\n--- PROCESSING AUTHORITATIVE DATA ---\n")
    
    for auth_data in AUTHORITATIVE_FSSP_DATA:
        auth_addr = normalize_address(auth_data.get("street", "") + " " + auth_data.get("city", ""))
        auth_name = normalize_name(auth_data.get("name", ""))
        city_state = f"{auth_data['city'].lower()}_{auth_data['state'].lower()}"
        name_key = f"{auth_name}_{city_state}"
        
        matched_record = None
        match_type = None
        
        # Level 1: Exact address match
        if auth_addr and auth_addr in existing_by_address:
            matched_record = existing_by_address[auth_addr]
            match_type = "ADDRESS"
        
        # Level 2: Name match in same city
        if not matched_record and name_key in existing_by_name:
            matched_record = existing_by_name[name_key]
            match_type = "NAME"
        
        # Level 3: Fuzzy name match (look for partial matches)
        if not matched_record:
            for key, loc in existing_by_name.items():
                if city_state in key and (auth_name in key or key.split('_')[0] in auth_name):
                    matched_record = loc
                    match_type = "FUZZY_NAME"
                    break
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Prepare standardized record
        standard_record = {
            "name": auth_data["name"],
            "affiliation": "FSSP",
            "entity_type": auth_data.get("location_type", "Parish"),
            "location_type": auth_data.get("location_type", "Parish"),
            "canonical_status": "In Full Communion",
            "rite": "Latin",
            "use_or_liturgy": "1962 Roman Missal",
            "street": auth_data.get("street", ""),
            "city": auth_data["city"],
            "state": auth_data["state"],
            "zip_code": auth_data.get("zip_code", ""),
            "country": "USA",
            "latitude": auth_data.get("latitude"),
            "longitude": auth_data.get("longitude"),
            "phone": auth_data.get("phone"),
            "website_url": auth_data.get("website_url"),
            "mass_schedule": normalize_schedule(auth_data.get("mass_schedule", "")),
            "notes": auth_data.get("notes"),
            "reliability": auth_data.get("reliability", "High"),
            "reliability_locked": True,
            "status": "ACTIVE",
            "visibility": "PUBLIC",
            "verified": True,
            "searchable": True,
            "exclude_flag": False,
            "tags": ["FSSP", "Latin Mass", "Traditional Latin Mass", "TLM", "Priestly Fraternity of St. Peter"],
            "updated_at": now,
            "updated_by": "fssp_reconciliation"
        }
        
        if matched_record:
            # Check if this is a duplicate we already processed
            record_id = str(matched_record.get("_id"))
            if record_id in processed_ids:
                # This is a duplicate - compare scores
                print(f"  ⚠️ DUPLICATE: {auth_data['name']} ({auth_data['city']}, {auth_data['state']})")
                report["duplicates_removed"] += 1
                continue
            
            processed_ids.add(record_id)
            
            # Check if geocode needs correction
            if auth_data.get("latitude") and auth_data.get("longitude"):
                old_lat = matched_record.get("latitude")
                old_lng = matched_record.get("longitude")
                if old_lat and old_lng:
                    # Check if significant difference (more than ~1 mile)
                    lat_diff = abs(float(old_lat) - float(auth_data["latitude"]))
                    lng_diff = abs(float(old_lng) - float(auth_data["longitude"]))
                    if lat_diff > 0.015 or lng_diff > 0.015:
                        report["geocode_corrections"] += 1
                        print(f"  🗺️ GEO FIX: {auth_data['name']} - coordinates updated")
            
            # Update existing record
            await db.mass_locations.update_one(
                {"_id": matched_record["_id"]},
                {"$set": standard_record}
            )
            report["records_updated"] += 1
            print(f"  ✅ UPDATED ({match_type}): {auth_data['name']} ({auth_data['city']}, {auth_data['state']})")
        
        else:
            # Create new record
            standard_record["id"] = str(uuid.uuid4())
            standard_record["location_id"] = standard_record["id"]
            standard_record["created_at"] = now
            standard_record["created_by"] = "fssp_reconciliation"
            standard_record["times_verification"] = {
                "confirmation_count": 1,
                "last_confirmed": now,
                "confidence_score": 60,
                "update_requests": 0
            }
            
            await db.mass_locations.insert_one(standard_record)
            report["records_created"] += 1
            print(f"  🆕 CREATED: {auth_data['name']} ({auth_data['city']}, {auth_data['state']})")
    
    # Find and remove orphan duplicates
    print("\n--- CHECKING FOR REMAINING DUPLICATES ---\n")
    
    # Re-fetch FSSP records after updates
    updated_fssp = await db.mass_locations.find({
        "affiliation": "FSSP"
    }).to_list(500)
    
    # Group by city/state
    by_city = {}
    for loc in updated_fssp:
        key = f"{loc['city'].lower()}_{loc['state'].lower()}"
        if key not in by_city:
            by_city[key] = []
        by_city[key].append(loc)
    
    # Check for duplicates in same city
    for city_key, locs in by_city.items():
        if len(locs) > 1:
            # Check for duplicate names
            names = {}
            for loc in locs:
                norm_name = normalize_name(loc.get("name", ""))
                if norm_name in names:
                    # Duplicate found - keep the one with better data
                    existing = names[norm_name]
                    existing_score = calculate_score(existing)
                    new_score = calculate_score(loc)
                    
                    if new_score > existing_score:
                        # Delete existing, keep new
                        await db.mass_locations.delete_one({"_id": existing["_id"]})
                        names[norm_name] = loc
                        report["duplicates_removed"] += 1
                        print(f"  🗑️ REMOVED DUP: {existing['name']} (lower score)")
                    else:
                        # Delete new, keep existing
                        await db.mass_locations.delete_one({"_id": loc["_id"]})
                        report["duplicates_removed"] += 1
                        print(f"  🗑️ REMOVED DUP: {loc['name']} (lower score)")
                else:
                    names[norm_name] = loc
    
    client.close()
    
    return report


if __name__ == "__main__":
    report = asyncio.run(reconcile_fssp())
    
    print("\n" + "=" * 70)
    print("RECONCILIATION REPORT")
    print("=" * 70)
    print(f"""
✔ Records Updated:        {report['records_updated']}
✔ Records Created:        {report['records_created']}
✔ Duplicates Removed:     {report['duplicates_removed']}
✔ Records Merged:         {report['records_merged']}
✔ Geocode Corrections:    {report['geocode_corrections']}
✔ Entries for Review:     {len(report['manual_review'])}
""")
    
    if report['manual_review']:
        print("\nManual Review Required:")
        for item in report['manual_review']:
            print(f"  - {item}")

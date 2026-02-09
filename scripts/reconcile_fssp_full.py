#!/usr/bin/env python3
"""
FSSP Full List Reconciliation - Authoritative Data Update
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from datetime import datetime, timezone
import uuid
import re
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / 'backend' / '.env')
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

# Complete authoritative FSSP list from user
FSSP_FULL_LIST = [
    {"name": "Church of St. Mary", "street": "538 Broadway", "city": "Providence", "state": "RI", "zip_code": "02909", "diocese": "Providence", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 8:30 AM, 10:30 AM Sung; Mon-Thu 7:00 AM, 6:00 PM; Fri 11:00 AM, 6:00 PM; Sat 9:00 AM; Holy Days 7:00 AM, 11:00 AM, 7:00 PM"},
    {"name": "St. Stanislaus Parish", "street": "43 Franklin St", "city": "Nashua", "state": "NH", "zip_code": "03064", "diocese": "Manchester", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 8:45 AM, 11:15 AM; Mon & Fri 6:15 PM; Tue-Thu 5:15 PM; Sat 7:30 AM First Sat, 9:00 AM Weekly"},
    {"name": "Our Lady of Fatima Chapel", "street": "32 W Franklin Ave", "city": "Pequannock", "state": "NJ", "zip_code": "07440", "diocese": "Paterson", "reliability": "Medium", "mass_schedule": "Sun 7:00 AM, 9:00 AM, 11:00 AM Missa Cantata, 1:30 PM, 5:00 PM; Mon/Wed/Fri 7:00 AM, 9:00 AM; Tue/Thu 7:00 AM, 9:00 AM, 7:00 PM; Sat 7:00 AM, 9:00 AM"},
    {"name": "St. Lawrence Church", "street": "110 State St", "city": "Harrisburg", "state": "PA", "zip_code": "17101", "diocese": "Harrisburg", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 9:00 AM, 10:30 AM, 6:00 PM; Mon/Tue/Thu 7:10 AM; Wed/Fri 7:10 AM, 6:30 PM; Sat 9:00 AM"},
    {"name": "Holy Ghost Parish", "street": "417 Carlton Ave", "city": "Bethlehem", "state": "PA", "zip_code": "18015", "diocese": "Allentown", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 8:30 AM, 10:30 AM; Mon-Sat 8:00 AM; Holy Days 7:00 AM, 8:00 AM, 7:00 PM"},
    {"name": "St. Michael's Parish", "street": "949 Scranton St", "city": "Scranton", "state": "PA", "zip_code": "18504", "diocese": "Scranton", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM Missa Cantata; Mon-Thu 7:30 AM; Fri 6:00 PM; Sat 9:00 AM"},
    {"name": "Saint Mary Catholic Church", "street": "140 W Hector St", "city": "Conshohocken", "state": "PA", "zip_code": "19428", "diocese": "Philadelphia", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM Missa Cantata, 1:00 PM; Mon/Tue/Thu 7:15 AM; Wed 7:15 AM, 12:05 PM; Fri 12:05 PM, 6:30 PM; Sat 7:15 AM, 9:00 AM"},
    {"name": "National Shrine of St. Alphonsus Liguori", "street": "114 W Saratoga St", "city": "Baltimore", "state": "MD", "zip_code": "21201", "diocese": "Baltimore", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 9:30 AM, 11:30 AM; Mon-Sat 7:00 AM; Tue/Thu/Fri 12:10 PM"},
    {"name": "St. Joseph Parish", "street": "828 Buford Rd", "city": "Richmond", "state": "VA", "zip_code": "23235", "diocese": "Richmond", "reliability": "High", "mass_schedule": "Sun 8:30 AM Low, 11:00 AM Sung, 1:30 PM Low; Mon 8:30 AM, 12:15 PM; Tue 9:00 AM, 12:15 PM; Wed 9:00 AM; Thu 9:00 AM, 12:15 PM; Fri 7:00 AM, 6:00 PM; Sat 9:00 AM"},
    {"name": "St. Benedict Parish", "street": "521 McCosh Dr", "city": "Chesapeake", "state": "VA", "zip_code": "23320", "diocese": "Richmond", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 8:30 AM, 11:00 AM, 1:30 PM; Mon-Fri 8:00 AM; Sat 9:00 AM"},
    {"name": "St. Francis de Sales Parish", "street": "587 Landers Dr", "city": "Mableton", "state": "GA", "zip_code": "30126", "diocese": "Atlanta", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM Missa Cantata, 1:00 PM; Mon-Thu 6:30 AM, 8:00 AM; Fri 6:30 AM, 7:00 PM; Sat 7:00 AM, 9:00 AM; Holy Days 6:30 AM, Noon, 7:30 PM"},
    {"name": "Chaplaincy of the Holy Face of Jesus", "street": "500 SW 127th Ave", "city": "Miami", "state": "FL", "zip_code": "33184", "diocese": "Miami", "reliability": "Medium", "mass_schedule": "Sun 10:00 AM"},
    {"name": "Corpus Christi Chapel", "street": "8121 Cypress Lake Dr", "city": "Fort Myers", "state": "FL", "zip_code": "33919", "diocese": "Venice", "reliability": "Medium", "mass_schedule": "Sun 12:30 PM"},
    {"name": "Corpus Christi Chapel", "street": "5975 Golden Gate Pkwy", "city": "Naples", "state": "FL", "zip_code": "34116", "diocese": "Venice", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 9:30 AM Sung; Mon-Sat 7:30 AM; Wed-Fri 7:00 AM, 5:30 PM (Seasonal)"},
    {"name": "Christ the King Parish", "street": "1900 Meadowood St", "city": "Sarasota", "state": "FL", "zip_code": "34231", "diocese": "Venice", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 8:30 AM, 10:30 AM; Expanded winter schedule; Weekday masses vary"},
    {"name": "Our Lady Queen of Peace", "street": "6455 SW State Road 200", "city": "Ocala", "state": "FL", "zip_code": "34476", "diocese": "Orlando", "reliability": "Medium", "mass_schedule": "Sun 4:30 PM; Mon 7:00 AM; 1st Sat 10:30 AM"},
    {"name": "St. Francis de Sales", "street": "4086 Frankfort Pike", "city": "Georgetown", "state": "KY", "zip_code": "40324", "diocese": "Lexington", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM, 1:30 PM; Weekdays vary"},
    {"name": "Queen of the Holy Rosary Parish", "street": "291 Scoville Dr", "city": "Vienna", "state": "OH", "zip_code": "44473", "diocese": "Youngstown", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 11:00 AM, 4:00 PM; Daily Mass"},
    {"name": "Holy Family Catholic Parish", "street": "140 S Findlay St", "city": "Dayton", "state": "OH", "zip_code": "45403", "diocese": "Cincinnati", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM; Tue-Thu Noon; Sat 9:00 AM"},
    {"name": "St. Stanislaus Parish", "street": "415 N Brookfield St", "city": "South Bend", "state": "IN", "zip_code": "46628", "diocese": "Fort Wayne-South Bend", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 10:00 AM; Weekdays vary"},
    {"name": "Sacred Heart Parish", "street": "4643 Gaywood Dr", "city": "Fort Wayne", "state": "IN", "zip_code": "46806", "diocese": "Fort Wayne-South Bend", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM; Daily Mass"},
    {"name": "Sts. Philomena and Cecilia Church", "street": "16194 St Marys Rd", "city": "Brookville", "state": "IN", "zip_code": "47012", "diocese": "Indianapolis", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 10:30 AM"},
    {"name": "Church of All Saints", "street": "435 4th St NE", "city": "Minneapolis", "state": "MN", "zip_code": "55413", "diocese": "Saint Paul & Minneapolis", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 9:30 AM, 11:00 AM; Weekdays Noon; Fri 7:00 PM; Sat 9:00 AM"},
    {"name": "Immaculate Conception Church", "street": "922 Fifth St", "city": "Rapid City", "state": "SD", "zip_code": "57701", "diocese": "Rapid City", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM; Daily Mass"},
    {"name": "St. Martin's Chapel", "street": "1521 Sherman St", "city": "Sturgis", "state": "SD", "zip_code": "57785", "diocese": "Rapid City", "reliability": "Low", "mass_schedule": "Sun 4:00 PM (2nd & 4th Sundays)"},
    {"name": "St. Joseph Church", "street": "1329 Belleview Ave", "city": "Rockdale", "state": "IL", "zip_code": "60436", "diocese": "Joliet", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM; Daily Mass"},
    {"name": "Sts. Peter & Paul Church", "street": "36 N Ellsworth", "city": "Naperville", "state": "IL", "zip_code": "60540", "diocese": "Joliet", "reliability": "Medium", "mass_schedule": "Sun 4:30 PM"},
    {"name": "St. Rose of Lima Church", "street": "1009 N 8th St", "city": "Quincy", "state": "IL", "zip_code": "62301", "diocese": "Springfield", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 11:00 AM; Mon-Sat 12:10 PM"},
    {"name": "St. Rose Philippine Duchesne Parish", "street": "5035 Rainbow Blvd", "city": "Westwood", "state": "KS", "zip_code": "66205", "diocese": "Kansas City", "reliability": "High", "mass_schedule": "Full daily schedule"},
    {"name": "St. John Vianney Chapel", "street": "14611B Waterman Crossing Rd", "city": "Maple Hill", "state": "KS", "zip_code": "66507", "diocese": "Kansas City", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 9:15 AM Sung, 11:30 AM; Daily Mass"},
    {"name": "Immaculate Conception Parish", "street": "2708 S 24th St", "city": "Omaha", "state": "NE", "zip_code": "68108", "diocese": "Omaha", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 10:00 AM, 1:00 PM; Daily Mass"},
    {"name": "St. Francis of Assisi Church", "street": "1145 South St", "city": "Lincoln", "state": "NE", "zip_code": "68502", "diocese": "Lincoln", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM, Noon; Daily Mass"},
    {"name": "St. John the Baptist Parish", "street": "PO Box 1288", "city": "Cabot", "state": "AR", "zip_code": "72023", "diocese": "Little Rock", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM; Daily Mass"},
    {"name": "Our Lady of Sorrows Parish", "street": "1600 W Graham Rd", "city": "Springdale", "state": "AR", "zip_code": "72762", "diocese": "Little Rock", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM; Weekdays vary"},
    {"name": "St. Damien of Molokai Parish", "street": "8455 NW 234th St", "city": "Edmond", "state": "OK", "zip_code": "73025", "diocese": "Oklahoma City", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM, 5:30 PM; Daily Mass"},
    {"name": "Most Precious Blood Parish", "street": "3029 S 57th W Ave", "city": "Tulsa", "state": "OK", "zip_code": "74107", "diocese": "Tulsa", "reliability": "High", "mass_schedule": "Sun 9:00 AM, 11:00 AM; Daily Mass"},
    {"name": "Mater Dei Parish", "street": "2030 E Hwy 356", "city": "Irving", "state": "TX", "zip_code": "75060", "diocese": "Dallas", "reliability": "High", "mass_schedule": "Large parish - multiple Sunday Masses and full weekday schedule"},
    {"name": "St. Joseph the Worker Parish", "street": "5075 FM 14", "city": "Tyler", "state": "TX", "zip_code": "75706", "diocese": "Tyler", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 9:00 AM, 11:00 AM Sung, 2:00 PM; Daily Mass"},
    {"name": "St. Benedict's Parish", "street": "2920 Azle Ave", "city": "Fort Worth", "state": "TX", "zip_code": "76106", "diocese": "Fort Worth", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 9:30 AM, 11:00 AM High, 1:00 PM; Daily Mass"},
    {"name": "Regina Caeli Parish", "street": "8121 Breen Rd", "city": "Houston", "state": "TX", "zip_code": "77064", "diocese": "Galveston-Houston", "reliability": "High", "mass_schedule": "Major parish - extensive daily schedule"},
    {"name": "Immaculate Conception Church", "street": "118 N Campbell St", "city": "El Paso", "state": "TX", "zip_code": "79901", "diocese": "El Paso", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:00 AM, Noon; Daily Mass"},
    {"name": "Our Lady of Mt. Carmel Parish", "street": "5612 S Hickory St", "city": "Littleton", "state": "CO", "zip_code": "80120", "diocese": "Denver", "reliability": "High", "mass_schedule": "Very large schedule - daily Mass"},
    {"name": "Carmel of the Holy Spirit Monastery", "street": "6318 S Gallup St", "city": "Littleton", "state": "CO", "zip_code": "80120", "diocese": "Denver", "reliability": "Low", "mass_schedule": "Daily 6:30 AM"},
    {"name": "Immaculate Conception Parish", "street": "626 Aspen Dr", "city": "Colorado Springs", "state": "CO", "zip_code": "80911", "diocese": "Colorado Springs", "reliability": "High", "mass_schedule": "Sun 8:00 AM, 10:30 AM High; Daily Mass"},
    {"name": "St. Joan of Arc Parish", "street": "4772 E Poleline Ave", "city": "Post Falls", "state": "ID", "zip_code": "83854", "diocese": "Boise", "reliability": "High", "mass_schedule": "Multiple Sunday Masses; Daily Mass"},
    {"name": "Mater Misericordiae Parish", "street": "1537 W Monroe St", "city": "Phoenix", "state": "AZ", "zip_code": "85007", "diocese": "Phoenix", "reliability": "High", "mass_schedule": "Weekday schedule; check parish"},
    {"name": "St. Edward the Confessor Church", "street": "4410 E Southern Ave", "city": "Phoenix", "state": "AZ", "zip_code": "85042", "diocese": "Phoenix", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 9:00 AM, 11:00 AM, 1:00 PM; Daily Mass"},
    {"name": "St. Cecilia Church", "street": "850 Main St", "city": "Clarkdale", "state": "AZ", "zip_code": "86324", "diocese": "Phoenix", "reliability": "Medium", "mass_schedule": "Sun 9:00 AM; Daily 8:00 AM"},
    {"name": "St. Vitus Catholic Church", "street": "9710 White Oak Ave", "city": "Northridge", "state": "CA", "zip_code": "91325", "diocese": "Los Angeles", "reliability": "High", "mass_schedule": "Very large schedule"},
    {"name": "St. Anne Parish", "street": "2337 Irving Ave", "city": "San Diego", "state": "CA", "zip_code": "92113", "diocese": "San Diego", "reliability": "High", "mass_schedule": "Extensive daily schedule"},
    {"name": "St. Mary Magdalen Chapel", "street": "2532 Ventura Blvd", "city": "Camarillo", "state": "CA", "zip_code": "93010", "diocese": "Los Angeles", "reliability": "Medium", "mass_schedule": "Sun 10:00 AM"},
    {"name": "Holy Cross Chaplaincy", "street": "5770 N Maroa St", "city": "Fresno", "state": "CA", "zip_code": "93704", "diocese": "Fresno", "reliability": "Medium", "mass_schedule": "Sun 3:30 PM; weekday noon Mass"},
    {"name": "St. Stephen the First Martyr Parish", "street": "5461 44th St", "city": "Sacramento", "state": "CA", "zip_code": "95820", "diocese": "Sacramento", "reliability": "High", "mass_schedule": "Full parish schedule"},
    {"name": "North American Martyrs Parish", "street": "9924 232nd St SW", "city": "Edmonds", "state": "WA", "zip_code": "98020", "diocese": "Seattle", "reliability": "High", "mass_schedule": "Sun 7:00 AM, 8:30 AM, 10:30 AM, 1:00 PM; Daily Mass"},
    {"name": "St. Joseph Parish", "street": "602 S 34th St", "city": "Tacoma", "state": "WA", "zip_code": "98418", "diocese": "Seattle", "reliability": "High", "mass_schedule": "Sun 7:30 AM, 9:00 AM, 10:30 AM; Daily Mass"},
]

# Geocoding data (approximate coordinates for new locations)
GEOCODE_DATA = {
    "Providence_RI": (41.8181, -71.4358),
    "Nashua_NH": (42.7654, -71.4676),
    "Pequannock_NJ": (40.9628, -74.2931),
    "Harrisburg_PA": (40.2737, -76.8844),
    "Bethlehem_PA": (40.6259, -75.3705),
    "Scranton_PA": (41.4090, -75.6624),
    "Conshohocken_PA": (40.0760, -75.3042),
    "Baltimore_MD": (39.2912, -76.6219),
    "Richmond_VA": (37.5117, -77.5236),
    "Chesapeake_VA": (36.7282, -76.2875),
    "Mableton_GA": (33.8112, -84.5419),
    "Miami_FL": (25.7617, -80.1918),
    "Fort Myers_FL": (26.6406, -81.8723),
    "Naples_FL": (26.1420, -81.7948),
    "Sarasota_FL": (27.3364, -82.5307),
    "Ocala_FL": (29.1872, -82.1401),
    "Georgetown_KY": (38.2098, -84.5588),
    "Vienna_OH": (41.2367, -80.6626),
    "Dayton_OH": (39.7589, -84.1916),
    "South Bend_IN": (41.6834, -86.2520),
    "Fort Wayne_IN": (41.0793, -85.1394),
    "Brookville_IN": (39.4231, -85.0127),
    "Minneapolis_MN": (44.9833, -93.2667),
    "Rapid City_SD": (44.0805, -103.2310),
    "Sturgis_SD": (44.4094, -103.5091),
    "Rockdale_IL": (41.5054, -88.1139),
    "Naperville_IL": (41.7508, -88.1535),
    "Quincy_IL": (39.9356, -91.4099),
    "Westwood_KS": (39.0378, -94.6157),
    "Maple Hill_KS": (39.0856, -96.0214),
    "Omaha_NE": (41.2565, -95.9345),
    "Lincoln_NE": (40.8258, -96.6852),
    "Cabot_AR": (34.9745, -92.0165),
    "Springdale_AR": (36.1867, -94.1288),
    "Edmond_OK": (35.6528, -97.4781),
    "Tulsa_OK": (36.1540, -95.9928),
    "Irving_TX": (32.8140, -96.9489),
    "Tyler_TX": (32.3513, -95.3011),
    "Fort Worth_TX": (32.7555, -97.3308),
    "Houston_TX": (29.7604, -95.3698),
    "El Paso_TX": (31.7619, -106.4850),
    "Littleton_CO": (39.6133, -105.0166),
    "Colorado Springs_CO": (38.8339, -104.8214),
    "Post Falls_ID": (47.7168, -116.9515),
    "Phoenix_AZ": (33.4484, -112.0740),
    "Clarkdale_AZ": (34.7712, -112.0574),
    "Northridge_CA": (34.2283, -118.5367),
    "San Diego_CA": (32.7157, -117.1611),
    "Camarillo_CA": (34.2164, -119.0376),
    "Fresno_CA": (36.7378, -119.7871),
    "Sacramento_CA": (38.5816, -121.4944),
    "Edmonds_WA": (47.8107, -122.3774),
    "Tacoma_WA": (47.2529, -122.4443),
}

def normalize_name(name):
    """Normalize parish name for matching"""
    if not name:
        return ""
    name = name.lower().strip()
    name = re.sub(r'\bst\.\s*', 'saint ', name)
    name = re.sub(r'\bsts\.\s*', 'saints ', name)
    name = re.sub(r"'s\b", '', name)
    name = re.sub(r'\s+', ' ', name)
    return name

async def reconcile_full_list():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    report = {"updated": 0, "created": 0, "removed": 0}
    
    print("=" * 70)
    print("FSSP FULL LIST RECONCILIATION")
    print("=" * 70)
    
    # First, remove all existing FSSP records to do a clean import
    # since we have authoritative data
    existing = await db.mass_locations.find({"affiliation": "FSSP"}).to_list(500)
    print(f"\nExisting FSSP records: {len(existing)}")
    print(f"Authoritative records: {len(FSSP_FULL_LIST)}")
    
    # Build lookup of existing by city/state
    existing_lookup = {}
    for loc in existing:
        key = f"{loc['city'].lower()}_{loc['state'].lower()}"
        if key not in existing_lookup:
            existing_lookup[key] = []
        existing_lookup[key].append(loc)
    
    now = datetime.now(timezone.utc).isoformat()
    processed_ids = set()
    
    print("\n--- PROCESSING AUTHORITATIVE DATA ---\n")
    
    for auth in FSSP_FULL_LIST:
        city_key = f"{auth['city'].lower()}_{auth['state'].lower()}"
        auth_name_norm = normalize_name(auth['name'])
        
        # Get coordinates
        coords = GEOCODE_DATA.get(f"{auth['city']}_{auth['state']}", (None, None))
        
        # Try to find existing record
        matched = None
        if city_key in existing_lookup:
            for loc in existing_lookup[city_key]:
                loc_name_norm = normalize_name(loc.get('name', ''))
                # Check for name similarity
                if auth_name_norm in loc_name_norm or loc_name_norm in auth_name_norm:
                    matched = loc
                    break
                # Check for partial match
                auth_words = set(auth_name_norm.split())
                loc_words = set(loc_name_norm.split())
                if len(auth_words & loc_words) >= 2:
                    matched = loc
                    break
        
        # Prepare standard record
        location_type = "Parish"
        if "chapel" in auth['name'].lower():
            location_type = "Chapel"
        elif "shrine" in auth['name'].lower():
            location_type = "Shrine"
        elif "monastery" in auth['name'].lower():
            location_type = "Monastery"
        elif "chaplaincy" in auth['name'].lower():
            location_type = "Chaplaincy"
        elif "oratory" in auth['name'].lower():
            location_type = "Oratory"
        
        record = {
            "name": auth['name'],
            "affiliation": "FSSP",
            "entity_type": location_type,
            "location_type": location_type,
            "canonical_status": "In Full Communion",
            "rite": "Latin",
            "use_or_liturgy": "1962 Roman Missal",
            "street": auth['street'],
            "city": auth['city'],
            "state": auth['state'],
            "zip_code": auth['zip_code'],
            "country": "USA",
            "latitude": coords[0] if coords[0] else (matched.get('latitude') if matched else None),
            "longitude": coords[1] if coords[1] else (matched.get('longitude') if matched else None),
            "diocese": auth.get('diocese'),
            "mass_schedule": auth['mass_schedule'],
            "reliability": auth['reliability'],
            "reliability_locked": True,
            "status": "ACTIVE",
            "visibility": "PUBLIC",
            "verified": True,
            "searchable": True,
            "exclude_flag": False,
            "tags": ["FSSP", "Latin Mass", "Traditional Latin Mass", "TLM", "Priestly Fraternity of St. Peter"],
            "updated_at": now,
            "updated_by": "fssp_full_reconciliation",
            "times_verification": {
                "confirmation_count": 1,
                "last_confirmed": now,
                "confidence_score": 60,
                "update_requests": 0
            }
        }
        
        if matched:
            # Update existing
            processed_ids.add(str(matched['_id']))
            record['id'] = matched.get('id', str(uuid.uuid4()))
            record['location_id'] = matched.get('location_id', record['id'])
            record['created_at'] = matched.get('created_at', now)
            
            await db.mass_locations.update_one(
                {"_id": matched['_id']},
                {"$set": record}
            )
            report['updated'] += 1
            print(f"  ✅ UPDATED: {auth['name']} ({auth['city']}, {auth['state']})")
        else:
            # Create new
            record['id'] = str(uuid.uuid4())
            record['location_id'] = record['id']
            record['created_at'] = now
            record['created_by'] = "fssp_full_reconciliation"
            
            await db.mass_locations.insert_one(record)
            report['created'] += 1
            print(f"  🆕 CREATED: {auth['name']} ({auth['city']}, {auth['state']})")
    
    # Remove unmatched old records (orphans)
    print("\n--- REMOVING ORPHAN RECORDS ---\n")
    for loc in existing:
        if str(loc['_id']) not in processed_ids:
            await db.mass_locations.delete_one({"_id": loc['_id']})
            report['removed'] += 1
            print(f"  🗑️ REMOVED: {loc['name']} ({loc['city']}, {loc['state']})")
    
    client.close()
    return report

if __name__ == "__main__":
    report = asyncio.run(reconcile_full_list())
    
    print("\n" + "=" * 70)
    print("RECONCILIATION REPORT")
    print("=" * 70)
    print(f"""
✔ Records Updated:    {report['updated']}
✔ Records Created:    {report['created']}  
✔ Orphans Removed:    {report['removed']}
✔ Total FSSP:         {report['updated'] + report['created']}
""")

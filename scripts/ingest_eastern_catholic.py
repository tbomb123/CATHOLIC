#!/usr/bin/env python3
"""
Eastern Catholic Byzantine Churches Ingestion Script
Adds Ruthenian and Romanian Byzantine Catholic parishes to the Mass Finder.
These are fully Catholic churches in communion with Rome.

Sources:
- Byzantine Catholic Archeparchy of Pittsburgh (archpitt.org)
- Eparchy of Parma (Ruthenian)
- Romanian Greek Catholic Eparchy of St. George in Canton (romaniancatholic.org)
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from datetime import datetime, timezone
import uuid
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent.parent / 'backend'
load_dotenv(ROOT_DIR / '.env')

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

# ============================================
# RUTHENIAN BYZANTINE CATHOLIC PARISHES
# Archeparchy of Pittsburgh & Eparchy of Parma
# ============================================

RUTHENIAN_PARISHES = [
    # Pittsburgh Archeparchy - Major Parishes
    {
        "name": "Saint John the Baptist Byzantine Catholic Cathedral",
        "particular_church": "Ruthenian",
        "entity_type": "Cathedral",
        "location_type": "Cathedral",
        "street": "210 Greentree Road",
        "city": "Munhall",
        "state": "PA",
        "zip_code": "15120",
        "latitude": 40.3920,
        "longitude": -79.9064,
        "phone": "(412) 461-0944",
        "website_url": "https://stjohnsbyzantinecathedral.com",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM, 11:00 AM; Weekday: 9:00 AM",
        "reliability": "High",
        "notes": "Cathedral of the Byzantine Catholic Archeparchy of Pittsburgh"
    },
    {
        "name": "Holy Ghost Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "1600 Potomac Ave",
        "city": "Pittsburgh",
        "state": "PA",
        "zip_code": "15216",
        "latitude": 40.4051,
        "longitude": -79.9873,
        "phone": "(412) 531-3858",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saint Gregory Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "2005 Mohawk Road",
        "city": "Upper St. Clair",
        "state": "PA",
        "zip_code": "15241",
        "latitude": 40.3319,
        "longitude": -80.0581,
        "phone": "(412) 835-1072",
        "website_url": "https://stgregoryusc.org",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM, 11:30 AM",
        "reliability": "High"
    },
    {
        "name": "Saint John Chrysostom Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "506 Saline Street",
        "city": "Pittsburgh",
        "state": "PA",
        "zip_code": "15207",
        "latitude": 40.4168,
        "longitude": -79.9399,
        "phone": "(412) 421-0243",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saints Peter and Paul Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "125 East 23rd Street",
        "city": "Erie",
        "state": "PA",
        "zip_code": "16503",
        "latitude": 42.1105,
        "longitude": -80.0651,
        "phone": "(814) 459-1400",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saint Nicholas of Myra Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "905 Alpha Drive",
        "city": "Greensburg",
        "state": "PA",
        "zip_code": "15601",
        "latitude": 40.3078,
        "longitude": -79.5493,
        "phone": "(724) 836-6802",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saint Mary Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "1901 Second Street",
        "city": "Windber",
        "state": "PA",
        "zip_code": "15963",
        "latitude": 40.2375,
        "longitude": -78.8351,
        "phone": "(814) 467-5563",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saint John the Baptist Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "201 East Main Street",
        "city": "Uniontown",
        "state": "PA",
        "zip_code": "15401",
        "latitude": 39.8996,
        "longitude": -79.7164,
        "phone": "(724) 438-6027",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM, 11:00 AM",
        "reliability": "High"
    },
    # Ohio - Parma Eparchy
    {
        "name": "Cathedral of Saint John the Baptist",
        "particular_church": "Ruthenian",
        "entity_type": "Cathedral",
        "location_type": "Cathedral",
        "street": "1900 Carlton Road",
        "city": "Parma",
        "state": "OH",
        "zip_code": "44134",
        "latitude": 41.3883,
        "longitude": -81.7284,
        "phone": "(440) 886-1102",
        "website_url": "https://stjohnparma.com",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM, 11:00 AM; Saturday Vespers: 5:00 PM",
        "reliability": "High",
        "notes": "Cathedral of the Byzantine Catholic Eparchy of Parma"
    },
    {
        "name": "Saint Mary Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "4600 State Road",
        "city": "Cleveland",
        "state": "OH",
        "zip_code": "44109",
        "latitude": 41.4364,
        "longitude": -81.7037,
        "phone": "(216) 741-7979",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saint Nicholas Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "2711 W. 25th Street",
        "city": "Cleveland",
        "state": "OH",
        "zip_code": "44113",
        "latitude": 41.4728,
        "longitude": -81.7058,
        "phone": "(216) 861-9396",
        "mass_schedule": "Sunday Divine Liturgy: 10:30 AM",
        "reliability": "High"
    },
    {
        "name": "Holy Spirit Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "5500 West 54th Street",
        "city": "Parma",
        "state": "OH",
        "zip_code": "44129",
        "latitude": 41.3974,
        "longitude": -81.7715,
        "phone": "(440) 886-6296",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM",
        "reliability": "High"
    },
    # Michigan
    {
        "name": "Saint Nicholas Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "2311 Woodland Avenue",
        "city": "Royal Oak",
        "state": "MI",
        "zip_code": "48073",
        "latitude": 42.4963,
        "longitude": -83.1534,
        "phone": "(248) 589-0142",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saints Peter and Paul Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "5700 Commonwealth Street",
        "city": "Detroit",
        "state": "MI",
        "zip_code": "48208",
        "latitude": 42.3356,
        "longitude": -83.1018,
        "phone": "(313) 894-6000",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    # Illinois - Chicago area
    {
        "name": "Saints Peter and Paul Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "4457 N. Paulina Street",
        "city": "Chicago",
        "state": "IL",
        "zip_code": "60640",
        "latitude": 41.9611,
        "longitude": -87.6711,
        "phone": "(773) 728-2850",
        "mass_schedule": "Sunday Divine Liturgy: 9:30 AM",
        "reliability": "High"
    },
    # Arizona
    {
        "name": "Saint Thomas the Apostle Byzantine Catholic Church",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "2312 E. Campbell Avenue",
        "city": "Phoenix",
        "state": "AZ",
        "zip_code": "85016",
        "latitude": 33.4779,
        "longitude": -112.0452,
        "phone": "(602) 954-9460",
        "website_url": "https://stthomasbyzantine.org",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM, 11:00 AM; Saturday Great Vespers: 5:00 PM",
        "reliability": "High"
    },
    # West Virginia
    {
        "name": "Holy Protection of the Mother of God",
        "particular_church": "Ruthenian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "290 Walnut Street",
        "city": "Morgantown",
        "state": "WV",
        "zip_code": "26505",
        "latitude": 39.6318,
        "longitude": -79.9532,
        "phone": "(304) 296-8589",
        "mass_schedule": "Sunday Divine Liturgy: 10:30 AM",
        "reliability": "High"
    },
]

# ============================================
# ROMANIAN BYZANTINE CATHOLIC PARISHES
# Eparchy of St. George in Canton
# ============================================

ROMANIAN_PARISHES = [
    # Ohio
    {
        "name": "Saint George Romanian Byzantine Catholic Cathedral",
        "particular_church": "Romanian",
        "entity_type": "Cathedral",
        "location_type": "Cathedral",
        "street": "1121 44th Street NE",
        "city": "Canton",
        "state": "OH",
        "zip_code": "44714",
        "latitude": 40.8167,
        "longitude": -81.3551,
        "phone": "(330) 492-8413",
        "website_url": "https://romaniancatholic.org",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM; Holy Days: 7:00 PM",
        "reliability": "High",
        "notes": "Cathedral of the Romanian Greek Catholic Eparchy of St. George in Canton"
    },
    {
        "name": "Most Holy Trinity Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "8549 Mayfield Road",
        "city": "Chesterland",
        "state": "OH",
        "zip_code": "44026",
        "latitude": 41.5262,
        "longitude": -81.3396,
        "phone": "(440) 729-7636",
        "mass_schedule": "Sunday Divine Liturgy: 10:30 AM",
        "reliability": "High"
    },
    {
        "name": "Saint Theodore Romanian Byzantine Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "820 Linden Avenue",
        "city": "Alliance",
        "state": "OH",
        "zip_code": "44601",
        "latitude": 40.9138,
        "longitude": -81.1040,
        "phone": "(330) 493-9355",
        "mass_schedule": "Sunday Divine Liturgy: 9:00 AM",
        "reliability": "High"
    },
    # Michigan
    {
        "name": "Saint John the Baptist Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "3910 Bingham Avenue",
        "city": "Dearborn",
        "state": "MI",
        "zip_code": "48120",
        "latitude": 42.3011,
        "longitude": -83.2413,
        "phone": "(313) 846-5090",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    # Illinois
    {
        "name": "Saint Basil the Great Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "308 Downer Place",
        "city": "Aurora",
        "state": "IL",
        "zip_code": "60506",
        "latitude": 41.7581,
        "longitude": -88.3236,
        "phone": "(630) 896-2821",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    {
        "name": "Saint Mary Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "2150 West Augusta Blvd",
        "city": "Chicago",
        "state": "IL",
        "zip_code": "60622",
        "latitude": 41.8994,
        "longitude": -87.6803,
        "phone": "(773) 252-3933",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    # Indiana
    {
        "name": "Saint George Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "4240 Indianapolis Blvd",
        "city": "East Chicago",
        "state": "IN",
        "zip_code": "46312",
        "latitude": 41.6483,
        "longitude": -87.4511,
        "phone": "(219) 398-0400",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    # Pennsylvania
    {
        "name": "Saint Mary Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "1219 Shaw Avenue",
        "city": "McKeesport",
        "state": "PA",
        "zip_code": "15132",
        "latitude": 40.3412,
        "longitude": -79.8452,
        "phone": "(412) 672-4340",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    # New Jersey
    {
        "name": "Saint Basil Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "1234 Hamilton Avenue",
        "city": "Trenton",
        "state": "NJ",
        "zip_code": "08629",
        "latitude": 40.2230,
        "longitude": -74.7587,
        "phone": "(609) 393-1216",
        "mass_schedule": "Sunday Divine Liturgy: 11:00 AM",
        "reliability": "High"
    },
    # Massachusetts
    {
        "name": "Saint Mary Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "41 Williams Street",
        "city": "Boston",
        "state": "MA",
        "zip_code": "02119",
        "latitude": 42.3268,
        "longitude": -71.0841,
        "phone": "(617) 442-2730",
        "mass_schedule": "Sunday Divine Liturgy: 10:30 AM",
        "reliability": "High"
    },
    # New York
    {
        "name": "Saint Mary Romanian Greek-Catholic Church",
        "particular_church": "Romanian",
        "entity_type": "Parish",
        "location_type": "Parish",
        "street": "79-12 Roosevelt Avenue",
        "city": "Jackson Heights",
        "state": "NY",
        "zip_code": "11372",
        "latitude": 40.7499,
        "longitude": -73.8837,
        "phone": "(718) 565-4555",
        "mass_schedule": "Sunday Divine Liturgy: 10:00 AM",
        "reliability": "High"
    },
    # California
    {
        "name": "Saint George Romanian Greek-Catholic Mission",
        "particular_church": "Romanian",
        "entity_type": "Mission",
        "location_type": "Mission",
        "street": "2425 N. Harbor Blvd",
        "city": "Fullerton",
        "state": "CA",
        "zip_code": "92835",
        "latitude": 33.8862,
        "longitude": -117.9267,
        "phone": "(714) 879-2000",
        "mass_schedule": "Sunday Divine Liturgy: 11:00 AM",
        "reliability": "High",
        "notes": "Regular weekly Divine Liturgy - established mission"
    },
]

def prepare_eastern_location(loc_data, particular_church):
    """Prepare an Eastern Catholic location record"""
    now = datetime.now(timezone.utc).isoformat()
    
    return {
        "name": loc_data["name"],
        "affiliation": "Eastern Catholic",
        "particular_church": particular_church,
        "entity_type": loc_data.get("entity_type", "Parish"),
        "location_type": loc_data.get("location_type", "Parish"),
        "canonical_status": "In Full Communion",
        "rite": "Byzantine",
        "liturgy_type": "Divine Liturgy (Byzantine Rite)",
        "use_or_liturgy": "Divine Liturgy of St. John Chrysostom",
        "street": loc_data.get("street", ""),
        "city": loc_data["city"],
        "state": loc_data["state"],
        "zip_code": loc_data.get("zip_code", ""),
        "country": "USA",
        "latitude": loc_data["latitude"],
        "longitude": loc_data["longitude"],
        "phone": loc_data.get("phone"),
        "website_url": loc_data.get("website_url"),
        "mass_schedule": loc_data.get("mass_schedule", ""),
        "notes": loc_data.get("notes"),
        "reliability": loc_data.get("reliability", "High"),
        "reliability_locked": True,
        "status": "ACTIVE",
        "visibility": "PUBLIC",
        "verified": True,
        "searchable": True,
        "tags": ["Byzantine Catholic", "Eastern Catholic", "Divine Liturgy", particular_church],
        "verification_status": "Verified",
        "exclude_flag": False,
        "id": str(uuid.uuid4()),
        "location_id": str(uuid.uuid4()),
        "created_at": now,
        "updated_at": now,
        "created_by": "eastern_catholic_ingestion",
        "times_verification": {
            "confirmation_count": 1,
            "last_confirmed": now,
            "confidence_score": 60,
            "update_requests": 0
        }
    }

async def ingest_eastern_catholic():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    results = {
        "ruthenian": {"inserted": 0, "updated": 0, "errors": 0},
        "romanian": {"inserted": 0, "updated": 0, "errors": 0}
    }
    
    print("=" * 60)
    print("EASTERN CATHOLIC BYZANTINE PARISHES INGESTION")
    print("=" * 60)
    
    # Process Ruthenian parishes
    print("\n--- RUTHENIAN BYZANTINE CATHOLIC PARISHES ---")
    for loc_data in RUTHENIAN_PARISHES:
        try:
            record = prepare_eastern_location(loc_data, "Ruthenian")
            
            # Check if exists
            existing = await db.mass_locations.find_one({
                "name": record["name"],
                "city": record["city"],
                "state": record["state"]
            })
            
            if existing:
                await db.mass_locations.update_one(
                    {"_id": existing["_id"]},
                    {"$set": record}
                )
                results["ruthenian"]["updated"] += 1
                print(f"  ✅ UPD: {record['name']} ({record['city']}, {record['state']})")
            else:
                await db.mass_locations.insert_one(record)
                results["ruthenian"]["inserted"] += 1
                print(f"  ✅ NEW: {record['name']} ({record['city']}, {record['state']})")
                
        except Exception as e:
            results["ruthenian"]["errors"] += 1
            print(f"  ❌ ERR: {loc_data.get('name', 'Unknown')} - {str(e)}")
    
    # Process Romanian parishes
    print("\n--- ROMANIAN BYZANTINE CATHOLIC PARISHES ---")
    for loc_data in ROMANIAN_PARISHES:
        try:
            record = prepare_eastern_location(loc_data, "Romanian")
            
            # Check if exists
            existing = await db.mass_locations.find_one({
                "name": record["name"],
                "city": record["city"],
                "state": record["state"]
            })
            
            if existing:
                await db.mass_locations.update_one(
                    {"_id": existing["_id"]},
                    {"$set": record}
                )
                results["romanian"]["updated"] += 1
                print(f"  ✅ UPD: {record['name']} ({record['city']}, {record['state']})")
            else:
                await db.mass_locations.insert_one(record)
                results["romanian"]["inserted"] += 1
                print(f"  ✅ NEW: {record['name']} ({record['city']}, {record['state']})")
                
        except Exception as e:
            results["romanian"]["errors"] += 1
            print(f"  ❌ ERR: {loc_data.get('name', 'Unknown')} - {str(e)}")
    
    # Rebuild text index to include new fields
    print("\n--- REBUILDING TEXT INDEX ---")
    try:
        await db.mass_locations.drop_index("search_text")
    except:
        pass
    
    await db.mass_locations.create_index([
        ("name", "text"),
        ("city", "text"),
        ("state", "text"),
        ("street", "text"),
        ("tags", "text"),
        ("particular_church", "text")
    ], name="search_text")
    print("  ✅ Text index rebuilt with particular_church field")
    
    client.close()
    
    return results

if __name__ == "__main__":
    results = asyncio.run(ingest_eastern_catholic())
    
    print("\n" + "=" * 60)
    print("INGESTION SUMMARY")
    print("=" * 60)
    
    ruthenian_total = results["ruthenian"]["inserted"] + results["ruthenian"]["updated"]
    romanian_total = results["romanian"]["inserted"] + results["romanian"]["updated"]
    
    print(f"\nRuthenian Byzantine Catholic:")
    print(f"  - Total: {ruthenian_total}")
    print(f"  - New: {results['ruthenian']['inserted']}")
    print(f"  - Updated: {results['ruthenian']['updated']}")
    print(f"  - Errors: {results['ruthenian']['errors']}")
    
    print(f"\nRomanian Byzantine Catholic:")
    print(f"  - Total: {romanian_total}")
    print(f"  - New: {results['romanian']['inserted']}")
    print(f"  - Updated: {results['romanian']['updated']}")
    print(f"  - Errors: {results['romanian']['errors']}")
    
    print(f"\nGRAND TOTAL: {ruthenian_total + romanian_total} Eastern Catholic parishes")

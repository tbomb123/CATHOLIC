#!/usr/bin/env python3
"""
Insert verified SSPX locations in Texas with HIGH reliability and locked status.
These are established worship sites that should NOT be auto-downgraded.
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

# Two verified SSPX locations in Texas
TEXAS_SSPX_LOCATIONS = [
    {
        "name": "Saint Francis of Assisi Mission",
        "affiliation": "SSPX",
        "entity_type": "Established Mission",
        "location_type": "Established Mission / Regular Mass Site",
        "canonical_status": "Canonically Irregular",
        "rite": "Latin",
        "use_or_liturgy": "1962 Roman Missal",
        "street": "2200 S. IH-35 Highway",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78704",
        "country": "USA",
        "latitude": 30.2354190,
        "longitude": -97.7412715,
        "phone": "+1 512 439 9702",
        "mass_schedule": "2nd & 4th Sunday - 4:00 PM",
        "notes": "Although titled 'Mission', this location has predictable recurring Masses. High Reliability - Established worship site.",
        # Reliability fields - LOCKED at HIGH
        "reliability": "High",
        "reliability_locked": True,
        # Visibility flags
        "status": "ACTIVE",
        "visibility": "PUBLIC",
        "verified": True,
        "searchable": True,
        # Tags for search
        "tags": ["Latin Mass", "Traditional Latin Mass", "SSPX", "TLM"],
        # Verification data - start with positive score
        "verification_status": "Verified",
        "times_verification": {
            "confirmation_count": 1,
            "last_confirmed": datetime.now(timezone.utc).isoformat(),
            "confidence_score": 60,
            "update_requests": 0,
            "history": [{
                "type": "admin_verified",
                "date": datetime.now(timezone.utc).isoformat(),
                "notes": "Manually verified and locked by admin"
            }]
        }
    },
    {
        "name": "Saint Joseph's Church",
        "affiliation": "SSPX",
        "entity_type": "Parish",
        "location_type": "Parish / Church",
        "canonical_status": "Canonically Irregular",
        "rite": "Latin",
        "use_or_liturgy": "1962 Roman Missal",
        "street": "7815 Orland Park",
        "city": "San Antonio",
        "state": "TX",
        "zip_code": "78213-3237",
        "country": "USA",
        "latitude": 29.5069081,
        "longitude": -98.5177980,
        "phone": "+1 210 525 0334",
        "mass_schedule": "Sunday - 7:30 AM, 10:00 AM; Saturday - 6:00 PM; 1st Friday - 6:00 PM",
        "notes": "Full parish with regular weekly schedule. High schedule density - multiple Sunday Masses.",
        # Reliability fields - LOCKED at HIGH
        "reliability": "High",
        "reliability_locked": True,
        # Visibility flags
        "status": "ACTIVE",
        "visibility": "PUBLIC",
        "verified": True,
        "searchable": True,
        # Tags for search
        "tags": ["Latin Mass", "Traditional Latin Mass", "SSPX", "TLM"],
        # Verification data - start with positive score
        "verification_status": "Verified",
        "times_verification": {
            "confirmation_count": 1,
            "last_confirmed": datetime.now(timezone.utc).isoformat(),
            "confidence_score": 60,
            "update_requests": 0,
            "history": [{
                "type": "admin_verified",
                "date": datetime.now(timezone.utc).isoformat(),
                "notes": "Manually verified and locked by admin"
            }]
        }
    }
]

async def insert_locations():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    results = {"inserted": [], "updated": [], "errors": []}
    
    for loc_data in TEXAS_SSPX_LOCATIONS:
        try:
            # Check if location already exists by name and city
            existing = await db.mass_locations.find_one({
                "name": loc_data["name"],
                "city": loc_data["city"],
                "state": loc_data["state"]
            })
            
            now = datetime.now(timezone.utc).isoformat()
            
            if existing:
                # Update existing record
                loc_data["updated_at"] = now
                loc_data["updated_by"] = "admin_script"
                await db.mass_locations.update_one(
                    {"_id": existing["_id"]},
                    {"$set": loc_data}
                )
                results["updated"].append({
                    "name": loc_data["name"],
                    "city": loc_data["city"],
                    "id": str(existing["_id"])
                })
                print(f"✅ UPDATED: {loc_data['name']} in {loc_data['city']}, {loc_data['state']}")
            else:
                # Insert new record
                loc_data["id"] = str(uuid.uuid4())
                loc_data["location_id"] = loc_data["id"]
                loc_data["created_at"] = now
                loc_data["updated_at"] = now
                loc_data["created_by"] = "admin_script"
                
                result = await db.mass_locations.insert_one(loc_data)
                results["inserted"].append({
                    "name": loc_data["name"],
                    "city": loc_data["city"],
                    "id": str(result.inserted_id)
                })
                print(f"✅ INSERTED: {loc_data['name']} in {loc_data['city']}, {loc_data['state']}")
                
        except Exception as e:
            results["errors"].append({
                "name": loc_data.get("name", "Unknown"),
                "error": str(e)
            })
            print(f"❌ ERROR: {loc_data.get('name', 'Unknown')} - {str(e)}")
    
    # Close connection
    client.close()
    
    return results

if __name__ == "__main__":
    results = asyncio.run(insert_locations())
    print("\n=== SUMMARY ===")
    print(f"Inserted: {len(results['inserted'])}")
    print(f"Updated: {len(results['updated'])}")
    print(f"Errors: {len(results['errors'])}")
    
    for loc in results["inserted"]:
        print(f"  - NEW: {loc['name']} ({loc['city']}) -> ID: {loc['id']}")
    for loc in results["updated"]:
        print(f"  - UPD: {loc['name']} ({loc['city']}) -> ID: {loc['id']}")

"""
Mass Map Data Ingestion Script
Performs structured data expansion and cleanup with UPDATE/CREATE logic
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import httpx
from motor.motor_asyncio import AsyncIOMotorClient

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'catholic_voices')

# Geocoding API (using Nominatim - free, no API key needed)
GEOCODING_URL = "https://nominatim.openstreetmap.org/search"

# Valid affiliations
VALID_AFFILIATIONS = ['Diocesan', 'FSSP', 'ICKSP', 'SSPX', 'Eastern Catholic', 'Ordinariate']

# Canonical status mapping
CANONICAL_STATUS_MAP = {
    'Diocesan': 'In Full Communion',
    'FSSP': 'In Full Communion',
    'ICKSP': 'In Full Communion',
    'Eastern Catholic': 'In Full Communion',
    'Ordinariate': 'In Full Communion',
    'SSPX': 'Canonically Irregular'
}

# Location type inference keywords
LOCATION_TYPE_KEYWORDS = {
    'Church': ['church', 'parish', 'cathedral', 'basilica'],
    'Chapel': ['chapel'],
    'Priory': ['priory'],
    'Mission': ['mission'],
    'Religious House': ['academy', 'novitiate', 'monastery', 'convent', 'seminary']
}

class MassMapIngestion:
    def __init__(self):
        self.client = None
        self.db = None
        self.stats = {
            'updated': 0,
            'created': 0,
            'skipped': 0,
            'geocoding_failed': 0,
            'errors': []
        }
    
    async def connect(self):
        """Connect to MongoDB"""
        self.client = AsyncIOMotorClient(MONGO_URL)
        self.db = self.client[DB_NAME]
        print(f"Connected to MongoDB: {DB_NAME}")
    
    async def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
    
    def infer_location_type(self, name: str) -> str:
        """Infer location type from name"""
        name_lower = name.lower()
        for loc_type, keywords in LOCATION_TYPE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in name_lower:
                    return loc_type
        return 'Church'  # Default
    
    def get_canonical_status(self, affiliation: str) -> str:
        """Get canonical status based on affiliation"""
        return CANONICAL_STATUS_MAP.get(affiliation, 'In Full Communion')
    
    def normalize_affiliation(self, affiliation: str) -> str:
        """Normalize affiliation to valid values"""
        if not affiliation:
            return 'Diocesan'
        
        aff_upper = affiliation.upper().strip()
        
        # Direct matches
        for valid in VALID_AFFILIATIONS:
            if valid.upper() == aff_upper:
                return valid
        
        # Partial matches
        if 'SSPX' in aff_upper or 'PIUS X' in aff_upper:
            return 'SSPX'
        if 'FSSP' in aff_upper or 'PETER' in aff_upper:
            return 'FSSP'
        if 'ICKSP' in aff_upper or 'CHRIST THE KING' in aff_upper:
            return 'ICKSP'
        if 'EASTERN' in aff_upper or 'BYZANTINE' in aff_upper or 'MELKITE' in aff_upper or 'MARONITE' in aff_upper or 'UKRAINIAN' in aff_upper or 'CHALDEAN' in aff_upper:
            return 'Eastern Catholic'
        if 'ORDINARIATE' in aff_upper or 'ANGLICAN' in aff_upper:
            return 'Ordinariate'
        
        return 'Diocesan'
    
    def normalize_rite(self, rite: str, affiliation: str) -> str:
        """Normalize rite field"""
        if not rite:
            if affiliation == 'SSPX':
                return 'Latin (1962)'
            return ''
        
        rite_lower = rite.lower()
        
        if '1962' in rite or 'tridentine' in rite_lower or 'traditional' in rite_lower:
            return 'Latin (1962)'
        if 'byzantine' in rite_lower:
            return 'Byzantine'
        if 'melkite' in rite_lower:
            return 'Melkite'
        if 'maronite' in rite_lower:
            return 'Maronite'
        if 'ukrainian' in rite_lower:
            return 'Ukrainian'
        if 'chaldean' in rite_lower:
            return 'Chaldean'
        if 'latin' in rite_lower:
            return 'Latin'
        
        return rite
    
    def normalize_website(self, website: str, affiliation: str) -> str:
        """Normalize website URL"""
        if not website:
            if affiliation == 'SSPX':
                return 'https://fsspx.today'
            return ''
        
        website = website.strip()
        
        # Handle "Find Mass times on fsspx.today" pattern
        if 'fsspx.today' in website.lower():
            return 'https://fsspx.today'
        
        # Add https if missing
        if website and not website.startswith('http'):
            website = 'https://' + website
        
        return website
    
    async def geocode_address(self, street: str, city: str, state: str, zip_code: str, country: str = 'USA') -> Optional[Dict[str, float]]:
        """Geocode an address using Nominatim"""
        try:
            address_parts = [p for p in [street, city, state, zip_code, country] if p]
            query = ', '.join(address_parts)
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    GEOCODING_URL,
                    params={
                        'q': query,
                        'format': 'json',
                        'limit': 1,
                        'countrycodes': 'us,ca'
                    },
                    headers={'User-Agent': 'CatholicVoicesAndPrayers/1.0'},
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    results = response.json()
                    if results:
                        return {
                            'latitude': float(results[0]['lat']),
                            'longitude': float(results[0]['lon'])
                        }
        except Exception as e:
            print(f"Geocoding error for {query}: {e}")
        
        return None
    
    async def find_existing_location(self, name: str, street: str, city: str, state: str) -> Optional[Dict]:
        """Find existing location by name, street, or city+state"""
        # Try exact name match
        existing = await self.db.locations.find_one({
            'name': {'$regex': f'^{name}$', '$options': 'i'}
        })
        if existing:
            return existing
        
        # Try street address match
        if street:
            existing = await self.db.locations.find_one({
                'street': {'$regex': f'^{street}$', '$options': 'i'},
                'city': {'$regex': f'^{city}$', '$options': 'i'},
                'state': {'$regex': f'^{state}$', '$options': 'i'}
            })
            if existing:
                return existing
        
        # Try name + city + state match (fuzzy)
        if city and state:
            existing = await self.db.locations.find_one({
                'name': {'$regex': name.split()[0], '$options': 'i'},  # First word of name
                'city': {'$regex': f'^{city}$', '$options': 'i'},
                'state': {'$regex': f'^{state}$', '$options': 'i'}
            })
            if existing:
                return existing
        
        return None
    
    def normalize_location(self, raw: Dict) -> Dict:
        """Normalize a raw location record to standard schema"""
        affiliation = self.normalize_affiliation(raw.get('affiliation', ''))
        
        normalized = {
            'name': raw.get('name', '').strip(),
            'affiliation': affiliation,
            'canonical_status': self.get_canonical_status(affiliation),
            'location_type': raw.get('location_type') or self.infer_location_type(raw.get('name', '')),
            'rite': self.normalize_rite(raw.get('rite', ''), affiliation),
            'street': raw.get('street', '').strip(),
            'city': raw.get('city', '').strip(),
            'state': raw.get('state', '').strip().upper()[:2] if raw.get('state') else '',
            'zip_code': raw.get('zip', raw.get('zip_code', '')).strip(),
            'country': raw.get('country', 'USA').strip(),
            'phone': raw.get('phone', '').strip() if raw.get('phone') else None,
            'website_url': self.normalize_website(raw.get('website', raw.get('website_url', '')), affiliation),
            'mass_schedule': raw.get('mass_times', raw.get('mass_schedule', '')).strip() if raw.get('mass_times') or raw.get('mass_schedule') else None,
            'notes': raw.get('notes', '').strip() if raw.get('notes') else None,
            'latitude': raw.get('latitude'),
            'longitude': raw.get('longitude'),
            'verification_status': raw.get('verification_status', 'Verified'),
            'updated_at': datetime.now(timezone.utc).isoformat(),
            'updated_by': 'data_ingestion'
        }
        
        return normalized
    
    async def process_location(self, raw: Dict) -> bool:
        """Process a single location - UPDATE if exists, CREATE if not"""
        try:
            normalized = self.normalize_location(raw)
            
            # Skip if no name
            if not normalized['name']:
                self.stats['skipped'] += 1
                return False
            
            # Find existing location
            existing = await self.find_existing_location(
                normalized['name'],
                normalized['street'],
                normalized['city'],
                normalized['state']
            )
            
            # Geocode if needed
            if not normalized['latitude'] or not normalized['longitude']:
                coords = await self.geocode_address(
                    normalized['street'],
                    normalized['city'],
                    normalized['state'],
                    normalized['zip_code'],
                    normalized['country']
                )
                
                if coords:
                    normalized['latitude'] = coords['latitude']
                    normalized['longitude'] = coords['longitude']
                else:
                    normalized['verification_status'] = 'Needs Review'
                    self.stats['geocoding_failed'] += 1
            
            if existing:
                # UPDATE existing record - only fill in missing data
                update_fields = {}
                for key, value in normalized.items():
                    if key in ['_id', 'id', 'location_id', 'created_at']:
                        continue
                    # Only update if new value exists and old is empty/None
                    existing_value = existing.get(key)
                    if value and (not existing_value or existing_value in ['', None, 'Unknown']):
                        update_fields[key] = value
                    # Always update these fields
                    elif key in ['canonical_status', 'updated_at', 'updated_by']:
                        update_fields[key] = value
                
                if update_fields:
                    await self.db.locations.update_one(
                        {'_id': existing['_id']},
                        {'$set': update_fields}
                    )
                    self.stats['updated'] += 1
                    print(f"  UPDATED: {normalized['name']} ({normalized['city']}, {normalized['state']})")
                else:
                    self.stats['skipped'] += 1
                    print(f"  SKIPPED (no changes): {normalized['name']}")
            else:
                # CREATE new record
                import uuid
                normalized['id'] = str(uuid.uuid4())
                normalized['location_id'] = normalized['id']
                normalized['created_at'] = datetime.now(timezone.utc).isoformat()
                normalized['exclude_flag'] = False
                
                await self.db.locations.insert_one(normalized)
                self.stats['created'] += 1
                print(f"  CREATED: {normalized['name']} ({normalized['city']}, {normalized['state']})")
            
            return True
            
        except Exception as e:
            self.stats['errors'].append(f"{raw.get('name', 'Unknown')}: {str(e)}")
            print(f"  ERROR: {raw.get('name', 'Unknown')} - {e}")
            return False
    
    async def ingest_batch(self, locations: List[Dict], batch_name: str = "Batch"):
        """Process a batch of locations"""
        print(f"\n{'='*60}")
        print(f"Processing {batch_name}: {len(locations)} locations")
        print('='*60)
        
        for i, loc in enumerate(locations):
            print(f"\n[{i+1}/{len(locations)}] Processing: {loc.get('name', 'Unknown')}")
            await self.process_location(loc)
            
            # Rate limiting for geocoding
            await asyncio.sleep(0.5)
        
        self.print_stats()
    
    def print_stats(self):
        """Print ingestion statistics"""
        print(f"\n{'='*60}")
        print("INGESTION STATISTICS")
        print('='*60)
        print(f"  Created:          {self.stats['created']}")
        print(f"  Updated:          {self.stats['updated']}")
        print(f"  Skipped:          {self.stats['skipped']}")
        print(f"  Geocoding Failed: {self.stats['geocoding_failed']}")
        print(f"  Errors:           {len(self.stats['errors'])}")
        
        if self.stats['errors']:
            print("\nErrors:")
            for err in self.stats['errors'][:10]:
                print(f"  - {err}")
            if len(self.stats['errors']) > 10:
                print(f"  ... and {len(self.stats['errors']) - 10} more")
    
    def reset_stats(self):
        """Reset statistics for new batch"""
        self.stats = {
            'updated': 0,
            'created': 0,
            'skipped': 0,
            'geocoding_failed': 0,
            'errors': []
        }


async def run_ingestion(json_data: List[Dict], batch_name: str = "Batch"):
    """Main entry point for ingestion"""
    ingestion = MassMapIngestion()
    
    try:
        await ingestion.connect()
        await ingestion.ingest_batch(json_data, batch_name)
    finally:
        await ingestion.close()
    
    return ingestion.stats


if __name__ == "__main__":
    # Example usage - will be called with actual data
    print("Mass Map Data Ingestion Script")
    print("Usage: Import and call run_ingestion(json_data, batch_name)")

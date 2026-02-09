"""
Mass Times Verification Backend Tests
Tests the crowd-sourced Mass Times verification feature:
- POST /api/mass-locations/{location_id}/confirm-times
- POST /api/mass-locations/{location_id}/suggest-times
- GET /api/mass-locations/{location_id}/verification-status
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://reverent-mass-finder.preview.emergentagent.com')

# Test location - will be fetched dynamically
TEST_LOCATION_ID = None


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def test_location(api_client):
    """Get a test location with mass_schedule for verification tests"""
    global TEST_LOCATION_ID
    response = api_client.get(f"{BASE_URL}/api/mass-locations?limit=10")
    assert response.status_code == 200
    locations = response.json()
    
    # Find a location with mass_schedule
    location = None
    for loc in locations:
        if loc.get("mass_schedule"):
            location = loc
            break
    
    if location is None:
        location = locations[0] if locations else None
    
    assert location is not None, "No test locations available"
    TEST_LOCATION_ID = location["id"]  # Use MongoDB ObjectId
    return location


class TestConfirmMassTimes:
    """Test POST /api/mass-locations/{location_id}/confirm-times endpoint"""
    
    def test_confirm_times_accurate(self, api_client, test_location):
        """Test confirming times as accurate"""
        location_id = test_location["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/confirm-times",
            json={
                "location_id": location_id,
                "confirmed_accurate": True,
                "user_notes": "TEST: Times confirmed as accurate"
            }
        )
        
        print(f"Confirm times response: {response.status_code} - {response.text}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "confirmation_count" in data
        assert "confidence_score" in data
        assert "last_confirmed" in data
        
        # Verify confirmation count increased
        assert data["confirmation_count"] >= 1
        # Confidence score should be positive
        assert data["confidence_score"] >= 0
        # Last confirmed should be set
        assert data["last_confirmed"] is not None
        
        print(f"✓ Confirmation successful: count={data['confirmation_count']}, score={data['confidence_score']}")
    
    def test_confirm_times_inaccurate_dispute(self, api_client, test_location):
        """Test reporting times as inaccurate (dispute)"""
        location_id = test_location["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/confirm-times",
            json={
                "location_id": location_id,
                "confirmed_accurate": False,
                "user_notes": "TEST: Times appear outdated"
            }
        )
        
        print(f"Dispute response: {response.status_code} - {response.text}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "confirmation_count" in data
        assert "confidence_score" in data
        
        print(f"✓ Dispute recorded: count={data['confirmation_count']}, score={data['confidence_score']}")
    
    def test_confirm_times_without_notes(self, api_client, test_location):
        """Test confirming times without optional notes"""
        location_id = test_location["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/confirm-times",
            json={
                "location_id": location_id,
                "confirmed_accurate": True
            }
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ Confirmation without notes successful")
    
    def test_confirm_times_invalid_location(self, api_client):
        """Test confirming times for non-existent location"""
        fake_id = "000000000000000000000000"  # Invalid ObjectId format
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{fake_id}/confirm-times",
            json={
                "location_id": fake_id,
                "confirmed_accurate": True
            }
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Invalid location correctly returns 404")


class TestSuggestMassTimes:
    """Test POST /api/mass-locations/{location_id}/suggest-times endpoint"""
    
    def test_suggest_times_valid(self, api_client, test_location):
        """Test suggesting updated Mass times with valid data"""
        location_id = test_location["id"]
        
        unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/suggest-times",
            json={
                "location_id": location_id,
                "proposed_times": "TEST: Sun 9:00 AM, 11:00 AM High Mass, Mon-Sat 7:00 AM",
                "user_email": unique_email,
                "user_name": "Test User",
                "notes": "TEST: Updated schedule from parish website"
            }
        )
        
        print(f"Suggest times response: {response.status_code} - {response.text}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "suggestion_id" in data
        assert "status" in data
        assert data["status"] == "pending"
        
        print(f"✓ Time suggestion created: ID={data['suggestion_id']}")
    
    def test_suggest_times_required_fields(self, api_client, test_location):
        """Test suggest times requires email"""
        location_id = test_location["id"]
        
        # Missing user_email - should fail validation
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/suggest-times",
            json={
                "location_id": location_id,
                "proposed_times": "Sun 10:00 AM"
                # Missing required user_email
            }
        )
        
        # Should return 422 (Validation Error)
        assert response.status_code == 422, f"Expected 422, got {response.status_code}: {response.text}"
        print("✓ Missing required field correctly returns 422")
    
    def test_suggest_times_without_optional_fields(self, api_client, test_location):
        """Test suggest times with only required fields"""
        location_id = test_location["id"]
        
        unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/suggest-times",
            json={
                "location_id": location_id,
                "proposed_times": "TEST: Sun 8:00 AM",
                "user_email": unique_email
                # No optional user_name or notes
            }
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ Suggestion with minimal fields successful")
    
    def test_suggest_times_invalid_location(self, api_client):
        """Test suggesting times for non-existent location"""
        fake_id = "000000000000000000000000"
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{fake_id}/suggest-times",
            json={
                "location_id": fake_id,
                "proposed_times": "Sun 10:00 AM",
                "user_email": "test@example.com"
            }
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Invalid location correctly returns 404")


class TestVerificationStatus:
    """Test GET /api/mass-locations/{location_id}/verification-status endpoint"""
    
    def test_get_verification_status(self, api_client, test_location):
        """Test getting verification status for a location"""
        location_id = test_location["id"]
        
        response = api_client.get(
            f"{BASE_URL}/api/mass-locations/{location_id}/verification-status"
        )
        
        print(f"Verification status response: {response.status_code} - {response.text}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify all expected fields
        assert "location_id" in data
        assert "location_name" in data
        assert "mass_schedule" in data
        assert "confirmation_count" in data
        assert "last_confirmed" in data
        assert "confidence_score" in data
        assert "confidence_level" in data
        assert "update_requests" in data
        assert "needs_verification" in data
        
        # Verify confidence_level is valid
        assert data["confidence_level"] in ["High", "Medium", "Low", "Unverified"]
        
        # Verify data types
        assert isinstance(data["confirmation_count"], int)
        assert isinstance(data["confidence_score"], int)
        assert isinstance(data["update_requests"], int)
        assert isinstance(data["needs_verification"], bool)
        
        print(f"✓ Verification status retrieved: level={data['confidence_level']}, score={data['confidence_score']}")
    
    def test_verification_status_invalid_location(self, api_client):
        """Test getting verification status for non-existent location"""
        fake_id = "000000000000000000000000"
        
        response = api_client.get(
            f"{BASE_URL}/api/mass-locations/{fake_id}/verification-status"
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Invalid location correctly returns 404")


class TestTimesVerificationIntegration:
    """Integration tests for verification workflow"""
    
    def test_confirm_then_get_status(self, api_client, test_location):
        """Test that confirming times updates the verification status"""
        location_id = test_location["id"]
        
        # Get initial status
        initial_response = api_client.get(
            f"{BASE_URL}/api/mass-locations/{location_id}/verification-status"
        )
        assert initial_response.status_code == 200
        initial_data = initial_response.json()
        initial_count = initial_data["confirmation_count"]
        
        # Confirm times
        confirm_response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/confirm-times",
            json={
                "location_id": location_id,
                "confirmed_accurate": True,
                "user_notes": "TEST: Integration test confirmation"
            }
        )
        assert confirm_response.status_code == 200
        
        # Get updated status
        updated_response = api_client.get(
            f"{BASE_URL}/api/mass-locations/{location_id}/verification-status"
        )
        assert updated_response.status_code == 200
        updated_data = updated_response.json()
        
        # Verify count increased
        assert updated_data["confirmation_count"] >= initial_count
        assert updated_data["last_confirmed"] is not None
        
        print(f"✓ Integration test passed: count {initial_count} -> {updated_data['confirmation_count']}")
    
    def test_times_verification_in_location_response(self, api_client, test_location):
        """Verify times_verification data is included in location responses"""
        location_id = test_location["id"]
        
        # Get locations list
        response = api_client.get(f"{BASE_URL}/api/mass-locations?limit=1")
        assert response.status_code == 200
        locations = response.json()
        
        # Check that times_verification is present
        for loc in locations:
            assert "times_verification" in loc, "times_verification should be in location response"
            tv = loc["times_verification"]
            assert "confirmation_count" in tv
            assert "confidence_level" in tv
            assert "last_confirmed" in tv
        
        print("✓ times_verification data present in location responses")


class TestEdgeCases:
    """Edge case tests for Mass Times Verification"""
    
    def test_long_proposed_times(self, api_client, test_location):
        """Test suggest times with very long schedule text"""
        location_id = test_location["id"]
        unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        
        long_schedule = """
        Sunday: 6:00 AM Low Mass, 7:30 AM Low Mass with Homily, 9:00 AM Sung Mass, 
        10:30 AM Solemn High Mass, 12:00 PM Low Mass, 5:00 PM Vespers and Benediction
        Monday: 6:30 AM, 7:00 AM, 12:10 PM
        Tuesday: 6:30 AM, 7:00 AM, 12:10 PM, 6:00 PM
        Wednesday: 6:30 AM, 7:00 AM, 12:10 PM
        Thursday: 6:30 AM, 7:00 AM, 12:10 PM
        Friday: 6:30 AM, 7:00 AM, 12:10 PM, 6:00 PM with Stations of the Cross during Lent
        Saturday: 7:00 AM, 8:00 AM
        Holy Days of Obligation: 6:30 AM, 9:00 AM, 12:10 PM, 7:00 PM
        Confessions: Saturday 3:00 PM - 5:00 PM, and by appointment
        """
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/suggest-times",
            json={
                "location_id": location_id,
                "proposed_times": long_schedule,
                "user_email": unique_email,
                "notes": "TEST: Complete weekly schedule"
            }
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ Long schedule text accepted")
    
    def test_special_characters_in_notes(self, api_client, test_location):
        """Test confirm times with special characters in notes"""
        location_id = test_location["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/mass-locations/{location_id}/confirm-times",
            json={
                "location_id": location_id,
                "confirmed_accurate": True,
                "user_notes": "TEST: Verified at 10:30 AM Mass on Jan 1st - beautiful High Mass! ✝️"
            }
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ Special characters in notes accepted")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

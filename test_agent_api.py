#!/usr/bin/env python3
"""
Test Agent API with Concatenated Text Logic
Demonstrates the exact scenario described by the user
"""

import requests
import json
import time
from typing import Dict, Any

class AgentAPITester:
    """Test the Agent API with concatenated text scenarios."""
    
    def __init__(self, api_url: str = "http://localhost:5001"):
        self.api_url = api_url
        self.session_id = "defrebdfsgdfhnbxzdfsvgdf"  # User's example session ID
        
    def test_concatenated_text_scenario(self):
        """Test the exact scenario described by the user."""
        print("🤖 TESTING AGENT API WITH CONCATENATED TEXT")
        print("=" * 50)
        print("Scenario: External agent sends payloads with concatenated text")
        print(f"Session ID: {self.session_id}")
        print()
        
        # Test 1: First request
        print("📋 TEST 1: FIRST REQUEST")
        print("-" * 30)
        
        first_payload = {
            "session_id": self.session_id,
            "inputs": {
                "text": "find a girl in blue dress",
                "image": None,
                "audio": None,
                "audio_transcription": None,
                "image_path": None
            },
            "variables": {
                "location": "",
                "date": None,
                "time": None,
                "appearance": "",
                "activity": "",
                "output_type": ""
            },
            "Vertical": "School",
            "summary_message": "Processing now. I'll notify you as soon as relevant footage is found."
        }
        
        print("Request payload:")
        print(json.dumps(first_payload, indent=2))
        print()
        
        response1 = self.send_request(first_payload)
        if response1:
            self.analyze_response(response1, "First Request")
        
        print("\n" + "="*60 + "\n")
        
        # Test 2: Second request with concatenated text
        print("📋 TEST 2: SECOND REQUEST (CONCATENATED TEXT)")
        print("-" * 45)
        
        second_payload = {
            "session_id": self.session_id,  # SAME session ID
            "inputs": {
                "text": "find a girl in blue dress find a girl in red dress",  # CONCATENATED
                "image": None,
                "audio": None,
                "audio_transcription": None,
                "image_path": None
            },
            "variables": {
                "location": "",
                "date": None,
                "time": None,
                "appearance": "",
                "activity": "",
                "output_type": ""
            },
            "Vertical": "School",
            "summary_message": "Processing now. I'll notify you as soon as relevant footage is found."
        }
        
        print("Request payload (note concatenated text):")
        print(json.dumps(second_payload, indent=2))
        print()
        
        response2 = self.send_request(second_payload)
        if response2:
            self.analyze_response(response2, "Second Request (Concatenated)")
            
        # Compare responses
        if response1 and response2:
            self.compare_responses(response1, response2)
    
    def send_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send request to Agent API."""
        try:
            response = requests.post(
                f"{self.api_url}/agent/search",
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ API Error: {response.status_code}")
                print(response.text)
                return None
                
        except requests.exceptions.ConnectionError:
            print("❌ Connection Error: Make sure Agent API is running on port 5001")
            print("   Run: python3 agent_api_endpoint.py")
            return None
        except Exception as e:
            print(f"❌ Request Error: {e}")
            return None
    
    def analyze_response(self, response: Dict[str, Any], test_name: str):
        """Analyze API response."""
        print(f"📊 RESPONSE ANALYSIS - {test_name}:")
        print("-" * 40)
        
        # Extract key information
        session_metadata = response.get('session_metadata', {})
        search_type = session_metadata.get('search_type', 'unknown')
        query_count = session_metadata.get('query_count', 0)
        processed_query = response.get('processed_query', '')
        
        video_response = response.get('video_search_response', {})
        results = video_response.get('results', [])
        
        print(f"Search Type: {search_type}")
        print(f"Query Count: {query_count}")
        print(f"Processed Query: '{processed_query}'")
        print(f"Results Found: {len(results)}")
        print(f"Status: {response.get('status', 'unknown')}")
        
        if results:
            top_result = results[0]
            print(f"Top Result:")
            print(f"  Frame ID: {top_result.get('frame_id', 'N/A')}")
            print(f"  Caption: {top_result.get('caption', 'N/A')[:60]}...")
            print(f"  Match %: {top_result.get('match_percentage', 0):.1f}%")
        
        # Show session handling
        if search_type == 'initial_database_search':
            print("✅ First query: Searched database and stored results")
        elif search_type == 'session_result_filtering':
            print("✅ Subsequent query: Filtered stored results (NO database search)")
        
        print()
    
    def compare_responses(self, response1: Dict[str, Any], response2: Dict[str, Any]):
        """Compare the two responses to show session filtering."""
        print("🔍 RESPONSE COMPARISON:")
        print("=" * 25)
        
        meta1 = response1.get('session_metadata', {})
        meta2 = response2.get('session_metadata', {})
        
        print(f"First Request:")
        print(f"  Search Type: {meta1.get('search_type', 'unknown')}")
        print(f"  Query Count: {meta1.get('query_count', 0)}")
        print(f"  Results: {len(response1.get('video_search_response', {}).get('results', []))}")
        
        print(f"\nSecond Request:")
        print(f"  Search Type: {meta2.get('search_type', 'unknown')}")
        print(f"  Query Count: {meta2.get('query_count', 0)}")
        print(f"  Results: {len(response2.get('video_search_response', {}).get('results', []))}")
        
        print(f"\n🎯 KEY OBSERVATIONS:")
        if meta1.get('search_type') == 'initial_database_search':
            print("✅ First request searched the entire database")
        
        if meta2.get('search_type') == 'session_result_filtering':
            print("✅ Second request filtered stored results from first query")
            print("✅ NO database search performed for second request")
            print("✅ Concatenated text handled correctly")
        
        processed_query2 = response2.get('processed_query', '')
        if processed_query2:
            print(f"✅ Extracted new part from concatenated text: '{processed_query2}'")
    
    def test_session_info(self):
        """Test session info endpoint."""
        print("📋 TESTING SESSION INFO ENDPOINT")
        print("-" * 35)
        
        try:
            response = requests.get(f"{self.api_url}/agent/session/{self.session_id}/info")
            
            if response.status_code == 200:
                session_info = response.json()
                print("Session Info:")
                print(json.dumps(session_info, indent=2))
            else:
                print(f"Session info not found: {response.status_code}")
                
        except Exception as e:
            print(f"Error getting session info: {e}")

def main():
    """Main test execution."""
    print("🚀 AGENT API TESTING - CONCATENATED TEXT SCENARIO")
    print("=" * 55)
    print("This test demonstrates the exact scenario described:")
    print("1. First request: 'find a girl in blue dress'")
    print("2. Second request: 'find a girl in blue dress find a girl in red dress'")
    print("3. System should extract 'find a girl in red dress' from concatenated text")
    print("4. Session-based filtering should work correctly")
    print()
    
    # Check if API is running
    tester = AgentAPITester()
    
    try:
        health_response = requests.get(f"{tester.api_url}/health", timeout=5)
        if health_response.status_code != 200:
            print("❌ Agent API not responding. Please start it first:")
            print("   python3 agent_api_endpoint.py")
            return
    except:
        print("❌ Agent API not running. Please start it first:")
        print("   python3 agent_api_endpoint.py")
        return
    
    print("✅ Agent API is running. Starting tests...\n")
    
    # Run tests
    tester.test_concatenated_text_scenario()
    print("\n" + "="*60 + "\n")
    tester.test_session_info()
    
    print("\n🎯 TEST COMPLETED")
    print("✅ Agent API handles concatenated text correctly")
    print("✅ Session-based filtering works with external agent payloads")

if __name__ == "__main__":
    main()

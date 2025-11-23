#!/usr/bin/env python3
"""
Test Examples for Pixtral Surveillance Agent API
=================================================

This script demonstrates how to use the session-based search API.

How it works:
1. Query 1: Search entire database → Store results in session_results table
2. Query 2+: Client sends COMBINED text → Server filters from stored results
"""

import requests
import json
import time

# API Configuration
API_URL = "http://localhost:5001"
SEARCH_ENDPOINT = f"{API_URL}/agent/search"
HEALTH_ENDPOINT = f"{API_URL}/health"


def check_health():
    """Check if API is healthy"""
    print("\n" + "="*70)
    print("🏥 Health Check")
    print("="*70)
    
    try:
        response = requests.get(HEALTH_ENDPOINT, timeout=5)
        print(f"Status: {response.status_code}")
        print(json.dumps(response.json(), indent=2))
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def example_1_basic_session():
    """Example 1: Basic Session-Based Search"""
    print("\n" + "="*70)
    print("📋 EXAMPLE 1: Basic Session-Based Search")
    print("="*70)
    
    session_id = "example_session_001"
    
    # Query 1: Initial search
    print("\n1️⃣  Query 1: Search database")
    payload1 = {
        "session_id": session_id,
        "inputs": {
            "text": "person parking"
        }
    }
    
    print(f"   Payload: {json.dumps(payload1, indent=4)}")
    
    response1 = requests.post(SEARCH_ENDPOINT, json=payload1, timeout=30)
    result1 = response1.json()
    
    print(f"\n   ✅ Search Type: {result1['session_metadata']['search_type']}")
    print(f"   ✅ Results: {result1['session_metadata']['total_results']}")
    
    time.sleep(3)
    
    # Query 2: Filter from stored results
    print("\n2️⃣  Query 2: Filter from stored results")
    print("   (Client combines: 'person parking' + 'with backpack')")
    
    payload2 = {
        "session_id": session_id,  # Same session ID!
        "inputs": {
            "text": "person parking with backpack"  # Combined by client
        }
    }
    
    print(f"   Payload: {json.dumps(payload2, indent=4)}")
    
    response2 = requests.post(SEARCH_ENDPOINT, json=payload2, timeout=30)
    result2 = response2.json()
    
    print(f"\n   ✅ Search Type: {result2['session_metadata']['search_type']}")
    print(f"   ✅ Results: {result2['session_metadata']['total_results']}")
    print(f"   ✅ Query: {result2['query_text']}")
    
    if result2['video_search_response']['results']:
        first = result2['video_search_response']['results'][0]
        print(f"\n   📊 First Result:")
        print(f"      Caption: {first['caption'][:50]}...")
        print(f"      Confidence: {first.get('confidence_percentage', 0):.2f}%")
        print(f"      Frame URL: {first['frame_url'][:60]}...")


def example_2_school_scenario():
    """Example 2: School Scenario (Your Use Case)"""
    print("\n" + "="*70)
    print("📋 EXAMPLE 2: School Scenario")
    print("="*70)
    
    session_id = "school_search_123"
    
    # Query 1
    print("\n1️⃣  Query 1: 'for school find a boy wearing jacket'")
    payload1 = {
        "session_id": session_id,
        "inputs": {
            "text": "for school find a boy wearing jacket"
        }
    }
    
    response1 = requests.post(SEARCH_ENDPOINT, json=payload1, timeout=30)
    result1 = response1.json()
    
    print(f"   ✅ Stored: {result1['session_metadata']['total_results']} results")
    
    time.sleep(3)
    
    # Query 2
    print("\n2️⃣  Query 2: Client combines with 'blue jacket'")
    print("   Combined text: 'for school find a boy wearing jacket blue jacket'")
    
    payload2 = {
        "session_id": session_id,
        "inputs": {
            "text": "for school find a boy wearing jacket blue jacket"
        }
    }
    
    response2 = requests.post(SEARCH_ENDPOINT, json=payload2, timeout=30)
    result2 = response2.json()
    
    print(f"   ✅ Filtered: {result2['session_metadata']['total_results']} results")


def example_3_curl_commands():
    """Example 3: CURL Commands for Testing"""
    print("\n" + "="*70)
    print("📋 EXAMPLE 3: CURL Commands")
    print("="*70)
    
    print("""
# Health Check
curl -X GET http://localhost:5001/health

# Query 1: Initial Search
curl -X POST http://localhost:5001/agent/search \\
  -H "Content-Type: application/json" \\
  -d '{
    "session_id": "test_001",
    "inputs": {
      "text": "person parking"
    }
  }'

# Query 2: Filter from stored results
curl -X POST http://localhost:5001/agent/search \\
  -H "Content-Type: application/json" \\
  -d '{
    "session_id": "test_001",
    "inputs": {
      "text": "person parking with backpack"
    }
  }'
""")


def example_4_postman_collection():
    """Example 4: Postman Collection"""
    print("\n" + "="*70)
    print("📋 EXAMPLE 4: Postman Collection")
    print("="*70)
    
    collection = {
        "info": {
            "name": "Pixtral Surveillance API",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "item": [
            {
                "name": "Health Check",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "http://localhost:5001/health",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "5001",
                        "path": ["health"]
                    }
                }
            },
            {
                "name": "Query 1 - Initial Search",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "session_id": "{{session_id}}",
                            "inputs": {
                                "text": "person parking"
                            }
                        }, indent=2)
                    },
                    "url": {
                        "raw": "http://localhost:5001/agent/search",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "5001",
                        "path": ["agent", "search"]
                    }
                }
            },
            {
                "name": "Query 2 - Filter Stored Results",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "session_id": "{{session_id}}",
                            "inputs": {
                                "text": "person parking with backpack"
                            }
                        }, indent=2)
                    },
                    "url": {
                        "raw": "http://localhost:5001/agent/search",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "5001",
                        "path": ["agent", "search"]
                    }
                }
            }
        ]
    }
    
    # Save to file
    with open('/home/tj-admin/ai-box-prod-snl/services/pixtral_surveillance/postman_collection.json', 'w') as f:
        json.dump(collection, f, indent=2)
    
    print("   ✅ Saved to: postman_collection.json")
    print("   📥 Import this file into Postman to test the API")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("🚀 PIXTRAL SURVEILLANCE API - TEST EXAMPLES")
    print("="*70)
    
    # Check if API is running
    if not check_health():
        print("\n❌ API is not running. Start it first:")
        print("   cd /home/tj-admin/ai-box-prod-snl/services/pixtral_surveillance")
        print("   source /home/tj-admin/pixtral-env/bin/activate")
        print("   python agent_api_endpoint_optimized.py")
        exit(1)
    
    # Run examples
    try:
        example_1_basic_session()
        time.sleep(2)
        # example_2_school_scenario()  # Uncomment if you have relevant data
        example_3_curl_commands()
        example_4_postman_collection()
        
        print("\n" + "="*70)
        print("✅ All examples completed!")
        print("="*70)
        print("\n📚 Additional Resources:")
        print("   🌐 Swagger UI: http://localhost:5001/swagger")
        print("   📄 Swagger HTML: /home/tj-admin/ai-box-prod-snl/services/pixtral_surveillance/api_swagger.html")
        print("   📥 Postman Collection: postman_collection.json")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


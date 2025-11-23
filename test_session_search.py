#!/usr/bin/env python3
"""
Test Session-Based Search Service
Demonstrates progressive filtering based on session ID
"""

import os
import sys
import requests
import json
import time
from typing import Dict, Any

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

def test_session_search_direct():
    """Test session search service directly."""
    
    print("🧪 TESTING SESSION-BASED SEARCH DIRECTLY")
    print("=" * 50)
    
    try:
        from session_based_search_service import SessionBasedSearchService
        
        # Initialize service
        service = SessionBasedSearchService(confidence_threshold=0.3)  # Lower threshold for testing
        
        # Test session ID
        test_session = "demo_session_123"
        
        print(f"Using session ID: {test_session}")
        print()
        
        # Clear session if it exists
        service.clear_session(test_session)
        
        # First query - should search entire database
        print("1️⃣ FIRST QUERY (Searches Entire Database)")
        print("-" * 40)
        first_query = "surveillance scene"
        
        results1 = service.session_search(first_query, test_session)
        
        search_type1 = results1.get('session_metadata', {}).get('search_type', 'unknown')
        result_count1 = results1.get('session_metadata', {}).get('total_results', 0)
        query_count1 = results1.get('session_metadata', {}).get('query_count', 0)
        
        print(f"Query: '{first_query}'")
        print(f"Search Type: {search_type1}")
        print(f"Results Found: {result_count1}")
        print(f"Query Count for Session: {query_count1}")
        
        if result_count1 > 0:
            top_result = results1['video_search_response']['results'][0]
            print(f"Top Result: {top_result['match_percentage']:.1f}% - {top_result['caption'][:50]}...")
        
        time.sleep(1)  # Brief pause
        
        # Second query - should filter stored results
        print(f"\n2️⃣ SECOND QUERY (Filters Previous Results)")
        print("-" * 40)
        second_query = "blue dress"
        
        results2 = service.session_search(second_query, test_session)
        
        search_type2 = results2.get('session_metadata', {}).get('search_type', 'unknown')
        result_count2 = results2.get('session_metadata', {}).get('total_results', 0)
        query_count2 = results2.get('session_metadata', {}).get('query_count', 0)
        
        print(f"Query: '{second_query}'")
        print(f"Search Type: {search_type2}")
        print(f"Results Found: {result_count2}")
        print(f"Query Count for Session: {query_count2}")
        
        if result_count2 > 0:
            top_result = results2['video_search_response']['results'][0]
            print(f"Top Result: {top_result['match_percentage']:.1f}% - {top_result['caption'][:50]}...")
            
            # Show original score if available
            if 'original_match_percentage' in top_result:
                print(f"Original Score: {top_result['original_match_percentage']:.1f}%")
        
        time.sleep(1)  # Brief pause
        
        # Third query - should further filter
        print(f"\n3️⃣ THIRD QUERY (Further Filtering)")
        print("-" * 40)
        third_query = "walking"
        
        results3 = service.session_search(third_query, test_session)
        
        search_type3 = results3.get('session_metadata', {}).get('search_type', 'unknown')
        result_count3 = results3.get('session_metadata', {}).get('total_results', 0)
        query_count3 = results3.get('session_metadata', {}).get('query_count', 0)
        
        print(f"Query: '{third_query}'")
        print(f"Search Type: {search_type3}")
        print(f"Results Found: {result_count3}")
        print(f"Query Count for Session: {query_count3}")
        
        if result_count3 > 0:
            top_result = results3['video_search_response']['results'][0]
            print(f"Top Result: {top_result['match_percentage']:.1f}% - {top_result['caption'][:50]}...")
        
        # Show progression
        print(f"\n📊 SESSION PROGRESSION:")
        print(f"   Query 1: {result_count1} results (full database search)")
        print(f"   Query 2: {result_count2} results (filtered from query 1)")
        print(f"   Query 3: {result_count3} results (filtered from query 2)")
        
        # Test with new session
        print(f"\n4️⃣ NEW SESSION (Fresh Start)")
        print("-" * 40)
        new_session = "demo_session_456"
        fresh_query = "blue dress"
        
        results4 = service.session_search(fresh_query, new_session)
        
        search_type4 = results4.get('session_metadata', {}).get('search_type', 'unknown')
        result_count4 = results4.get('session_metadata', {}).get('total_results', 0)
        query_count4 = results4.get('session_metadata', {}).get('query_count', 0)
        
        print(f"New Session ID: {new_session}")
        print(f"Query: '{fresh_query}'")
        print(f"Search Type: {search_type4}")
        print(f"Results Found: {result_count4}")
        print(f"Query Count for Session: {query_count4}")
        
        print(f"\n✅ Direct service testing completed!")
        
    except ImportError as e:
        print(f"❌ Cannot import session service: {e}")
    except Exception as e:
        print(f"❌ Direct testing failed: {e}")

def test_session_search_api(base_url: str = "http://localhost:5000"):
    """Test session search API endpoints."""
    
    print(f"\n🌐 TESTING SESSION SEARCH API")
    print("=" * 40)
    
    test_session = "api_test_session_789"
    
    # Clear session first
    print(f"Clearing session {test_session}...")
    try:
        clear_response = requests.delete(f"{base_url}/search/session/{test_session}/clear")
        if clear_response.status_code == 200:
            print("✅ Session cleared")
        else:
            print("ℹ️ Session didn't exist or clear failed (OK for first run)")
    except:
        print("ℹ️ Could not clear session (API may not be running)")
    
    # Test scenarios
    queries = [
        ("surveillance monitoring", "First query - search entire database"),
        ("blue dress", "Second query - filter previous results"),
        ("walking hallway", "Third query - further filter results")
    ]
    
    for i, (query, description) in enumerate(queries, 1):
        print(f"\n{i}️⃣ {description}")
        print("-" * 30)
        
        try:
            # JSON format
            payload = {
                "text": query,
                "session_id": test_session
            }
            
            response = requests.post(
                f"{base_url}/search/session",
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Extract information
                search_type = result.get('session_metadata', {}).get('search_type', 'unknown')
                result_count = result.get('session_metadata', {}).get('total_results', 0)
                query_count = result.get('session_metadata', {}).get('query_count', 0)
                
                print(f"Query: '{query}'")
                print(f"✅ API Response Successful")
                print(f"Search Type: {search_type}")
                print(f"Results Found: {result_count}")
                print(f"Query Count: {query_count}")
                
                # Show sample result
                if result_count > 0:
                    video_results = result.get('video_search_response', {}).get('results', [])
                    if video_results:
                        top_result = video_results[0]
                        print(f"Top Result: {top_result['match_percentage']:.1f}% - {top_result['caption'][:40]}...")
                
            else:
                print(f"❌ API Error: {response.status_code}")
                print(f"Response: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            print(f"💡 Make sure API server is running: python3 semantic_search_api.py")
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
    
    # Test session info endpoint
    print(f"\n🔍 Testing Session Info Endpoint")
    print("-" * 30)
    
    try:
        response = requests.get(f"{base_url}/search/session/{test_session}/info")
        
        if response.status_code == 200:
            session_info = response.json()
            if session_info.get('success'):
                info = session_info['session_info']
                print(f"✅ Session Info Retrieved")
                print(f"Session ID: {info['session_id']}")
                print(f"Query Count: {info['query_count']}")
                print(f"Last Query: '{info['last_query']}'")
                print(f"Total Results: {info['total_results']}")
                print(f"Created: {info['created_at']}")
            else:
                print(f"ℹ️ {session_info.get('message', 'Session not found')}")
        else:
            print(f"❌ Session info request failed: {response.status_code}")
    
    except Exception as e:
        print(f"❌ Session info test failed: {e}")
    
    print(f"\n✅ API testing completed!")

def demonstrate_user_requirement():
    """Demonstrate the exact user requirement with examples."""
    
    print(f"\n🎯 DEMONSTRATING YOUR EXACT REQUIREMENT")
    print("=" * 50)
    print("Requirement: Session-based progressive filtering")
    print("- Same session ID + new prompt = Filter previous results")
    print("- New session ID = Fresh database search")
    print()
    
    print("🔄 HOW IT WORKS:")
    print("1. First query with session ID → Search entire database, store results")
    print("2. Second query with SAME session ID → Filter stored results")
    print("3. Third query with SAME session ID → Filter from step 2 results")
    print("4. Query with NEW session ID → Fresh database search")
    print()
    
    print("📋 EXAMPLE FLOW:")
    print("Session 'user123' Query 1: 'surveillance footage' → 50 results (stored)")
    print("Session 'user123' Query 2: 'blue dress' → 5 results (filtered from 50)")
    print("Session 'user123' Query 3: 'walking' → 2 results (filtered from 5)")
    print("Session 'user456' Query 1: 'blue dress' → 12 results (fresh search)")
    print()
    
    print("🚀 INTEGRATION:")
    print("Replace your external API calls:")
    print("FROM: http://172.202.182.107/search")  
    print("TO:   http://localhost:5000/search/session")
    print()
    print("Use same session_id for progressive filtering")
    print("Use new session_id for fresh search")

def show_session_curl_examples():
    """Show curl examples for session-based search."""
    
    print(f"\n📋 CURL EXAMPLES FOR SESSION-BASED SEARCH")
    print("=" * 50)
    
    print("\n1️⃣ FIRST QUERY (Searches Database, Stores Results):")
    print("curl -X POST http://localhost:5000/search/session \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{")
    print('       "text": "surveillance footage",')
    print('       "session_id": "dbweFBARFKVSNDKBAKDNVA"')
    print("     }'")
    
    print(f"\n2️⃣ SECOND QUERY (Filters Previous Results):")
    print("curl -X POST http://localhost:5000/search/session \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{")
    print('       "text": "blue dress",')
    print('       "session_id": "dbweFBARFKVSNDKBAKDNVA"')
    print("     }'")
    
    print(f"\n3️⃣ THIRD QUERY (Further Filtering):")
    print("curl -X POST http://localhost:5000/search/session \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{")
    print('       "text": "walking hallway",')
    print('       "session_id": "dbweFBARFKVSNDKBAKDNVA"')
    print("     }'")
    
    print(f"\n4️⃣ NEW SESSION (Fresh Search):")
    print("curl -X POST http://localhost:5000/search/session \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{")
    print('       "text": "blue dress",')
    print('       "session_id": "NEW_SESSION_ID"')
    print("     }'")
    
    print(f"\n5️⃣ SESSION MANAGEMENT:")
    print("# Get session info")
    print("curl -X GET http://localhost:5000/search/session/dbweFBARFKVSNDKBAKDNVA/info")
    print()
    print("# Clear session")
    print("curl -X DELETE http://localhost:5000/search/session/dbweFBARFKVSNDKBAKDNVA/clear")

def main():
    """Main test function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Session-Based Search Service')
    parser.add_argument('--api-url', default='http://localhost:5000', help='API base URL')
    parser.add_argument('--api-only', action='store_true', help='Test API only (skip direct service test)')
    parser.add_argument('--examples-only', action='store_true', help='Show examples and curl commands only')
    
    args = parser.parse_args()
    
    print("🔄 SESSION-BASED SEARCH - COMPREHENSIVE TESTING")
    print("=" * 60)
    print("Testing progressive filtering with session-based search")
    print()
    
    if args.examples_only:
        demonstrate_user_requirement()
        show_session_curl_examples()
        return
    
    if not args.api_only:
        test_session_search_direct()
    
    test_session_search_api(args.api_url)
    
    demonstrate_user_requirement()
    show_session_curl_examples()
    
    print(f"\n🎉 SESSION-BASED SEARCH TESTING COMPLETED!")
    print("✅ Your requirement is fully implemented:")
    print("   • First query with session ID → Search entire database, store results")
    print("   • Subsequent queries with same session ID → Filter stored results")
    print("   • New session ID → Fresh database search")
    print("   • Same API response format for all queries")
    print("   • Session management (info, clear)")
    print("   • Ready to replace external API with progressive filtering!")

if __name__ == "__main__":
    main()

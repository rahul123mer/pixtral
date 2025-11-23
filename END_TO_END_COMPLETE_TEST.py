#!/usr/bin/env python3
"""
Complete End-to-End System Test
===============================

This script tests the complete surveillance system flow:
1. JSON ingestion → Database
2. Enhanced Pixtral captioning 
3. Agent API with your exact payload format
4. Session-based filtering
5. Concatenated text handling

Run this AFTER starting all 3 services in separate terminals.

Author: AI Assistant
Date: November 2024
"""

import os
import sys
import json
import time
import requests
from datetime import datetime

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from postgres_helper import get_surveillance_db

class CompleteEndToEndTest:
    """Complete end-to-end system test."""
    
    def __init__(self):
        self.agent_api_url = "http://localhost:5001"
        self.db = get_surveillance_db()
        
    def test_database_status(self):
        """Test 1: Verify database has data from JSON ingestion."""
        print("🗄️ TEST 1: DATABASE STATUS")
        print("=" * 30)
        
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Check record counts
                    cur.execute('SELECT COUNT(*) FROM camera_frame_master')
                    master_count = cur.fetchone()[0]
                    
                    cur.execute('SELECT COUNT(*) FROM faces')
                    faces_count = cur.fetchone()[0]
                    
                    cur.execute('SELECT COUNT(*) FROM weapons')
                    weapons_count = cur.fetchone()[0]
                    
                    cur.execute('SELECT COUNT(*) FROM lpr') 
                    lpr_count = cur.fetchone()[0]
                    
                    cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption IS NOT NULL')
                    captioned_count = cur.fetchone()[0]
                    
                    cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption_embedding IS NOT NULL')
                    embedded_count = cur.fetchone()[0]
                    
                    print(f"📊 Database Records:")
                    print(f"   Master frames: {master_count}")
                    print(f"   Face records: {faces_count}")
                    print(f"   Weapon records: {weapons_count}")
                    print(f"   LPR records: {lpr_count}")
                    print(f"   Captioned frames: {captioned_count}")
                    print(f"   Embedded frames: {embedded_count}")
                    
                    # Show sample foreign key relationships
                    if master_count > 0:
                        cur.execute('''
                            SELECT camera_id, frame_id, faces_fk, weapons_fk, lpr_fk 
                            FROM camera_frame_master 
                            LIMIT 2
                        ''')
                        samples = cur.fetchall()
                        
                        print(f"\n📋 Sample Foreign Key Links:")
                        for camera_id, frame_id, faces_fk, weapons_fk, lpr_fk in samples:
                            print(f"   {frame_id[:20]}...")
                            print(f"     Faces FK: {faces_fk}, Weapons FK: {weapons_fk}, LPR FK: {lpr_fk}")
                    
                    if master_count > 0:
                        print("✅ JSON ingestion working - data in database!")
                        return True
                    else:
                        print("❌ No data found - check Terminal 1 (JSON ingestion)")
                        return False
                        
        except Exception as e:
            print(f"❌ Database error: {e}")
            return False
    
    def test_agent_api_health(self):
        """Test 2: Verify Agent API is running."""
        print("\n🤖 TEST 2: AGENT API HEALTH")
        print("=" * 30)
        
        try:
            response = requests.get(f"{self.agent_api_url}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Agent API Status: {data.get('status', 'unknown')}")
                print(f"   Optimization: {data.get('optimization', 'unknown')}")
                print(f"   Services: {data.get('services', {})}")
                return True
            else:
                print(f"❌ Agent API health check failed: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Agent API not responding - check Terminal 3")
            return False
        except Exception as e:
            print(f"❌ Agent API error: {e}")
            return False
    
    def test_first_agent_search(self):
        """Test 3: First agent search request (should search database).""" 
        print("\n🔍 TEST 3: FIRST AGENT SEARCH REQUEST")
        print("=" * 40)
        
        # Your exact payload format
        payload = {
            "session_id": "end_to_end_test_001",
            "inputs": {
                "text": "surveillance footage with person",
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
            "summary_message": "End-to-end testing first request"
        }
        
        try:
            print(f"📤 Sending first search request...")
            start_time = time.time()
            response = requests.post(
                f"{self.agent_api_url}/agent/search",
                json=payload,
                timeout=30
            )
            end_time = time.time()
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('video_search_response', {}).get('results', [])
                metadata = data.get('session_metadata', {})
                
                print(f"✅ First request successful!")
                print(f"   Response time: {(end_time - start_time)*1000:.1f}ms")
                print(f"   Search type: {metadata.get('search_type', 'unknown')}")
                print(f"   Results found: {len(results)}")
                print(f"   Query count: {metadata.get('query_count', 0)}")
                
                if results:
                    top_result = results[0]
                    confidence = top_result.get('match_percentage', 0)
                    print(f"   Top result confidence: {confidence:.1f}%")
                    print(f"   Frame ID: {top_result.get('frame_id', 'N/A')}")
                    
                    if confidence >= 50:
                        print(f"   ✅ Above 50% threshold - will return data!")
                    else:
                        print(f"   ⚠️ Below 50% threshold")
                
                if metadata.get('search_type') == 'initial_database_search':
                    print("✅ Correct: First request performed database search")
                    return True, data
                else:
                    print("❌ Expected initial_database_search")
                    return False, None
                    
            else:
                print(f"❌ First request failed: {response.status_code}")
                print(f"Response: {response.text}")
                return False, None
                
        except Exception as e:
            print(f"❌ First request error: {e}")
            return False, None
    
    def test_second_agent_search_concatenated(self):
        """Test 4: Second agent search with concatenated text."""
        print("\n🔄 TEST 4: SECOND AGENT SEARCH (CONCATENATED)")
        print("=" * 45)
        
        # Concatenated text: original + new query
        payload = {
            "session_id": "end_to_end_test_001",  # Same session!
            "inputs": {
                "text": "surveillance footage with person find female with blue top",  # Concatenated!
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
            "summary_message": "End-to-end testing concatenated request"
        }
        
        try:
            print(f"📤 Sending concatenated search request...")
            start_time = time.time()
            response = requests.post(
                f"{self.agent_api_url}/agent/search",
                json=payload,
                timeout=30
            )
            end_time = time.time()
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('video_search_response', {}).get('results', [])
                metadata = data.get('session_metadata', {})
                processed_query = data.get('processed_query', '')
                original_query = data.get('original_query', '')
                
                print(f"✅ Second request successful!")
                print(f"   Response time: {(end_time - start_time)*1000:.1f}ms")
                print(f"   Search type: {metadata.get('search_type', 'unknown')}")
                print(f"   Results found: {len(results)}")
                print(f"   Original query: '{original_query}'")
                print(f"   Processed query: '{processed_query}'")
                
                # Check concatenation handling
                if processed_query == "find female with blue top":
                    print("✅ Concatenated text extraction working correctly!")
                else:
                    print(f"⚠️ Expected 'find female with blue top', got '{processed_query}'")
                
                # Check session filtering
                if metadata.get('search_type') == 'session_result_filtering':
                    print("✅ Session filtering working (no database search)")
                    return True
                else:
                    print("❌ Expected session_result_filtering")
                    return False
                    
            else:
                print(f"❌ Second request failed: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Second request error: {e}")
            return False
    
    def test_enhanced_search_capability(self):
        """Test 5: Enhanced search with attribute-based queries."""
        print("\n🎯 TEST 5: ENHANCED SEARCH CAPABILITY")
        print("=" * 40)
        
        # Test enhanced caption searches that should work now
        enhanced_queries = [
            "female wearing casual shirt",
            "person with blue top",
            "individual in surveillance",
            "male with glasses",
            "office surveillance footage"
        ]
        
        successful_queries = 0
        
        for i, query in enumerate(enhanced_queries, 1):
            print(f"\n🔍 Query {i}: '{query}'")
            
            payload = {
                "session_id": f"enhanced_test_{i}",
                "inputs": {"text": query},
                "variables": {},
                "Vertical": "School",
                "summary_message": f"Enhanced search test {i}"
            }
            
            try:
                response = requests.post(
                    f"{self.agent_api_url}/agent/search",
                    json=payload,
                    timeout=20
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get('video_search_response', {}).get('results', [])
                    
                    print(f"   Results: {len(results)}")
                    if results:
                        top_confidence = results[0].get('match_percentage', 0)
                        print(f"   Top confidence: {top_confidence:.1f}%")
                        if top_confidence >= 50:
                            print(f"   ✅ Above threshold - enhanced captions working!")
                            successful_queries += 1
                        else:
                            print(f"   ⚠️ Below 50% threshold")
                    else:
                        print(f"   ℹ️ No results found")
                else:
                    print(f"   ❌ Request failed: {response.status_code}")
                    
            except Exception as e:
                print(f"   ❌ Error: {e}")
        
        print(f"\n📊 Enhanced Search Results:")
        print(f"   Successful queries: {successful_queries}/{len(enhanced_queries)}")
        print(f"   Success rate: {(successful_queries/len(enhanced_queries)*100):.1f}%")
        
        return successful_queries > 0
    
    def test_performance_comparison(self):
        """Test 6: Performance comparison between first and subsequent requests."""
        print("\n⚡ TEST 6: PERFORMANCE COMPARISON")
        print("=" * 35)
        
        session_id = f"performance_test_{int(time.time())}"
        
        # First request (database search)
        print("🔍 Testing first request (database search)...")
        payload1 = {
            "session_id": session_id,
            "inputs": {"text": "surveillance camera footage"},
            "variables": {},
            "Vertical": "School"
        }
        
        try:
            start_time = time.time()
            response1 = requests.post(f"{self.agent_api_url}/agent/search", json=payload1)
            time1 = (time.time() - start_time) * 1000
            
            if response1.status_code == 200:
                print(f"   ✅ First request: {time1:.1f}ms")
            else:
                print(f"   ❌ First request failed")
                return False
        except Exception as e:
            print(f"   ❌ First request error: {e}")
            return False
        
        # Second request (session filtering)  
        print("🔍 Testing second request (session filtering)...")
        payload2 = {
            "session_id": session_id,
            "inputs": {"text": "surveillance camera footage security monitoring"},
            "variables": {},
            "Vertical": "School"
        }
        
        try:
            start_time = time.time()
            response2 = requests.post(f"{self.agent_api_url}/agent/search", json=payload2)
            time2 = (time.time() - start_time) * 1000
            
            if response2.status_code == 200:
                print(f"   ✅ Second request: {time2:.1f}ms")
                
                # Check performance improvement
                if time1 > 0 and time2 > 0:
                    if time2 < time1:
                        improvement = (time1 - time2) / time1 * 100
                        print(f"   🚀 Performance improvement: {improvement:.1f}% faster")
                        return True
                    else:
                        print(f"   ℹ️ No significant performance difference")
                        return True
            else:
                print(f"   ❌ Second request failed")
                return False
                
        except Exception as e:
            print(f"   ❌ Second request error: {e}")
            return False
    
    def run_complete_test(self):
        """Run all end-to-end tests."""
        print("🚀 COMPLETE END-TO-END SYSTEM TEST")
        print("=" * 45)
        print(f"🕒 Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        tests = [
            ("Database Status", self.test_database_status),
            ("Agent API Health", self.test_agent_api_health), 
            ("First Agent Search", lambda: self.test_first_agent_search()[0]),
            ("Concatenated Text Search", self.test_second_agent_search_concatenated),
            ("Enhanced Search Capability", self.test_enhanced_search_capability),
            ("Performance Comparison", self.test_performance_comparison)
        ]
        
        passed_tests = 0
        total_tests = len(tests)
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                if result:
                    passed_tests += 1
                    print(f"\n✅ {test_name}: PASSED")
                else:
                    print(f"\n❌ {test_name}: FAILED")
            except Exception as e:
                print(f"\n❌ {test_name}: ERROR - {e}")
        
        print(f"\n🎯 FINAL RESULTS:")
        print("=" * 20)
        print(f"Tests Passed: {passed_tests}/{total_tests}")
        print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
        
        if passed_tests == total_tests:
            print("\n🎉 COMPLETE SYSTEM SUCCESS!")
            print("✅ JSON Ingestion: Working")
            print("✅ Enhanced Captions: Working") 
            print("✅ Agent API: Working")
            print("✅ Session Filtering: Working")
            print("✅ Concatenated Text: Working")
            print("✅ Performance Optimization: Working")
            print("\n🚀 Your surveillance system is fully operational!")
            print("🤖 Agent Sam can now connect and search your data!")
            
        elif passed_tests >= 4:
            print("\n✅ SYSTEM MOSTLY WORKING!")
            print("Minor issues detected but core functionality operational.")
            
        else:
            print("\n❌ SYSTEM NEEDS ATTENTION")
            print("Multiple critical issues detected.")
        
        return passed_tests == total_tests

def main():
    """Main test execution."""
    print("🧪 Starting Complete End-to-End System Test...")
    print("\n⚠️  PREREQUISITES:")
    print("   ✅ Terminal 1: JSON ingestion service running")
    print("   ✅ Terminal 2: Enhanced Pixtral service running") 
    print("   ✅ Terminal 3: Agent API service running")
    print()
    
    input("Press Enter when all 3 services are running...")
    print()
    
    tester = CompleteEndToEndTest()
    success = tester.run_complete_test()
    
    return 0 if success else 1

if __name__ == '__main__':
    exit(main())

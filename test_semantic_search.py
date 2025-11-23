#!/usr/bin/env python3
"""
Test script for Semantic Search Service
Demonstrates the functionality with example queries
"""

import os
import sys
import requests
import json
from typing import Dict, Any

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

def test_api_endpoint(base_url: str = "http://localhost:5000"):
    """Test the REST API endpoints"""
    
    print("🧪 TESTING SEMANTIC SEARCH API")
    print("=" * 50)
    
    # Test queries
    test_queries = [
        "find a girl in blue dress",
        "person with weapon",
        "license plate recognition",
        "man walking in hallway",
        "security camera footage"
    ]
    
    # Test health check
    print("1️⃣ Testing Health Check...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            health_data = response.json()
            print(f"   Service: {health_data.get('service')}")
            print(f"   Semantic service available: {health_data.get('semantic_service_available')}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to API: {e}")
        print(f"💡 Make sure to start the API first: python3 semantic_search_api.py")
        return
    
    # Test stats
    print("\n2️⃣ Testing Stats...")
    try:
        response = requests.get(f"{base_url}/stats")
        if response.status_code == 200:
            stats = response.json()
            if stats['success']:
                print("✅ Stats retrieved successfully")
                print(f"   Total captions with embeddings: {stats.get('total_captions_with_embeddings')}")
                print(f"   Confidence threshold: {stats.get('confidence_threshold')}")
                print(f"   Embedding model: {stats.get('embedding_model')}")
            else:
                print(f"❌ Stats error: {stats.get('error')}")
        else:
            print(f"❌ Stats request failed: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Stats request failed: {e}")
    
    # Test simple search endpoint (user's exact requirements)
    print("\n3️⃣ Testing Simple Search Endpoint (Your Requirements)...")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n   Query {i}: '{query}'")
        
        try:
            # Test with form data (as per user's curl example)
            form_data = {
                'text': query,
                'session_id': f'test_session_{i}'
            }
            
            response = requests.post(f"{base_url}/search/simple", data=form_data)
            
            if response.status_code == 200:
                result = response.json()
                
                if result['success']:
                    total_results = result.get('total_results', 0)
                    print(f"   ✅ Found {total_results} results above 60% confidence")
                    
                    # Show top 3 results
                    for j, res in enumerate(result['results'][:3], 1):
                        print(f"      {j}. Frame ID: {res['frame_id']}")
                        print(f"         Clip ID: {res['clip_id']}")
                        print(f"         Confidence: {res['confidence_percentage']:.1f}%")
                        print(f"         Caption: {res['caption'][:60]}...")
                        print(f"         Frame Path: {res['frame_path']}")
                        print(f"         Clip Path: {res['clip_path']}")
                        print()
                else:
                    print(f"   ❌ Search error: {result.get('error')}")
            else:
                print(f"   ❌ Request failed: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Request error: {e}")
    
    # Test external format endpoint
    print("\n4️⃣ Testing External API Format...")
    
    query = "find a girl in blue dress"
    try:
        # Mimic the external API curl command
        files = {
            'session_id': (None, 'dbweFBARFKVSNDKBAKDNVA'),
            'time_range': (None, ''),
            'client': (None, ''),
            'date_range': (None, ''),
            'module': (None, ''),
            'text': (None, query),
            'person_name': (None, ''),
            'vertical': (None, '')
        }
        
        response = requests.post(f"{base_url}/search/external-format", files=files)
        
        if response.status_code == 200:
            result = response.json()
            
            session_id = result.get('session_id')
            video_results = result.get('video_search_response', {}).get('results', [])
            
            print(f"   ✅ External format response received")
            print(f"   Session ID: {session_id}")
            print(f"   Results: {len(video_results)}")
            
            # Show top result in external format
            if video_results:
                top_result = video_results[0]
                print(f"\n   Top Result:")
                print(f"   - Match Percentage: {top_result['match_percentage']:.1f}%")
                print(f"   - Caption: {top_result['caption']}")
                print(f"   - Frame URL: {top_result['frame_url']}")
                print(f"   - Clip Path: {top_result['clip_path']}")
        else:
            print(f"   ❌ External format test failed: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ External format test error: {e}")
    
    print("\n✅ API testing completed!")
    print("\n💡 Usage Examples:")
    print(f"   curl -X POST {base_url}/search/simple \\")
    print("        -F 'text=find a girl in blue dress' \\")
    print("        -F 'session_id=test123'")


def test_direct_service():
    """Test the semantic search service directly"""
    
    print("\n🔬 TESTING SEMANTIC SEARCH SERVICE DIRECTLY")  
    print("=" * 50)
    
    try:
        from semantic_search_service import SemanticSearchService
        
        # Initialize service
        print("Initializing semantic search service...")
        service = SemanticSearchService(confidence_threshold=0.6)
        
        # Test queries
        test_queries = [
            "find a girl in blue dress",
            "person with weapon knife",
            "car license plate",
            "man walking corridor"
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n{i}️⃣ Testing query: '{query}'")
            
            # Perform search
            results = service.semantic_search(query, top_k=5)
            
            if results['success']:
                found = results.get('results_found', 0)
                total_checked = results.get('total_captions_checked', 0)
                
                print(f"   ✅ Success: {found} results from {total_checked} captions")
                
                # Show results
                for j, result in enumerate(results['results'], 1):
                    print(f"      {j}. Frame: {result['frame_id']}")
                    print(f"         Confidence: {result['confidence_percentage']:.1f}%")
                    print(f"         Caption: {result['caption'][:50]}...")
                    print(f"         Camera: {result['camera_id']}")
                    print(f"         Detection: {result['detection_type']}")
            else:
                error = results.get('error', results.get('message', 'Unknown error'))
                print(f"   ❌ Failed: {error}")
        
        print("\n✅ Direct service testing completed!")
        
    except ImportError as e:
        print(f"❌ Cannot import service: {e}")
        print("💡 Make sure you're in the correct directory and dependencies are installed")
    except Exception as e:
        print(f"❌ Service test error: {e}")


def show_curl_examples():
    """Show example curl commands for testing"""
    
    print("\n📋 CURL EXAMPLES FOR TESTING")
    print("=" * 40)
    
    base_url = "http://localhost:5000"
    
    examples = [
        {
            'title': '1️⃣ Simple Search (Your Requirements)',
            'description': 'Returns frame_id, clip_id, paths, captions for matches > 60%',
            'curl': f"""curl -X POST {base_url}/search/simple \\
     -F 'text=find a girl in blue dress' \\
     -F 'session_id=test123'"""
        },
        {
            'title': '2️⃣ External API Format',
            'description': 'Matches your external API format exactly',
            'curl': f"""curl -X POST {base_url}/search/external-format \\
     -F 'session_id=dbweFBARFKVSNDKBAKDNVA' \\
     -F 'time_range=' \\
     -F 'client=' \\
     -F 'date_range=' \\
     -F 'module=' \\
     -F 'text=find a girl in blue dress' \\
     -F 'person_name=' \\
     -F 'vertical='"""
        },
        {
            'title': '3️⃣ JSON Search',
            'description': 'Full JSON API with custom confidence',
            'curl': f"""curl -X POST {base_url}/search \\
     -H 'Content-Type: application/json' \\
     -d '{{"query": "person with weapon", "confidence_threshold": 0.7, "top_k": 5}}'"""
        },
        {
            'title': '4️⃣ Health Check',
            'description': 'Check if service is running',
            'curl': f"curl -X GET {base_url}/health"
        },
        {
            'title': '5️⃣ Statistics',
            'description': 'Get service statistics',
            'curl': f"curl -X GET {base_url}/stats"
        }
    ]
    
    for example in examples:
        print(f"\n{example['title']}")
        print(f"Description: {example['description']}")
        print(f"Command:")
        print(f"{example['curl']}")
        print()


def main():
    """Main test function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Semantic Search Service')
    parser.add_argument('--api-url', default='http://localhost:5000', help='API base URL')
    parser.add_argument('--direct', action='store_true', help='Test service directly (no API)')
    parser.add_argument('--examples', action='store_true', help='Show curl examples only')
    
    args = parser.parse_args()
    
    print("🔍 SEMANTIC SEARCH SERVICE - TESTING SUITE")
    print("=" * 60)
    
    if args.examples:
        show_curl_examples()
        return
    
    if args.direct:
        test_direct_service()
    else:
        test_api_endpoint(args.api_url)
        
    print("\n🎯 SUMMARY:")
    print("The Semantic Search Service provides:")
    print("✅ Semantic similarity matching using embeddings")
    print("✅ 60%+ confidence threshold filtering")
    print("✅ Frame ID, Clip ID, and path retrieval from child tables") 
    print("✅ Caption descriptions as requested")
    print("✅ REST API compatible with your external API format")
    print("✅ Direct integration with surveillance database")
    
    print("\n🚀 DEPLOYMENT:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Start API server: python3 semantic_search_api.py")
    print("3. Test with curl commands shown above")


if __name__ == "__main__":
    main()

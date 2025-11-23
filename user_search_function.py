#!/usr/bin/env python3
"""
User Search Function - Step 3 Implementation
Takes user prompt as input and returns search results with >50% confidence
"""

import os
import sys
import json
from typing import Dict, List, Any, Optional

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from session_based_search_service import SessionBasedSearchService

class UserSearchFunction:
    """
    Main user-facing search function that implements Step 3 requirements:
    - Takes user prompt as input
    - Calls search API
    - Matches embeddings with stored captions
    - Returns results with >50% confidence
    - Provides frame_id, clip_id, paths, and caption
    """
    
    def __init__(self, confidence_threshold: float = 0.5):
        """
        Initialize the search function.
        
        Args:
            confidence_threshold: Minimum confidence for results (default 50%)
        """
        self.confidence_threshold = confidence_threshold
        self.search_service = SessionBasedSearchService(confidence_threshold=confidence_threshold)
        
        print(f"🔍 User Search Function initialized with {confidence_threshold*100}% confidence threshold")
    
    def search_surveillance_footage(self, user_prompt: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Main search function as specified in Step 3.
        
        Args:
            user_prompt: User's search text (e.g., "find a girl in blue dress")
            session_id: Optional session ID for progressive filtering
            
        Returns:
            Dictionary with video_search_response containing results
        """
        try:
            print(f"🔍 Searching for: '{user_prompt}'")
            
            if session_id:
                print(f"📋 Using session ID: {session_id}")
                # Use session-based search for progressive filtering
                results = self.search_service.session_search(user_prompt, session_id)
            else:
                # Use regular semantic search
                print("📋 Using regular semantic search (no session)")
                semantic_results = self.search_service.semantic_service.semantic_search(
                    user_prompt, 
                    top_k=50
                )
                
                # Convert semantic_search results to expected API format
                if semantic_results.get('success', False):
                    search_results_list = semantic_results.get('results', [])
                    # Format to match API structure
                    results = self._format_semantic_results_to_api(user_prompt, search_results_list)
                else:
                    results = self._format_error_response(user_prompt, semantic_results.get('error', 'Search failed'))
            
            # Extract and validate results
            video_response = results.get('video_search_response', {})
            search_results = video_response.get('results', [])
            
            print(f"✅ Found {len(search_results)} results above {self.confidence_threshold*100}% confidence")
            
            # Show sample results
            if search_results:
                sample = search_results[0]
                print(f"📊 Top result:")
                print(f"   Frame ID: {sample.get('frame_id', 'N/A')}")
                print(f"   Clip ID: {sample.get('clip_id', 'N/A')}")
                print(f"   Caption: {sample.get('caption', '')[:60]}...")
                print(f"   Match: {sample.get('match_percentage', 0):.1f}%")
            
            return results
            
        except Exception as e:
            print(f"❌ Search error: {e}")
            return self._format_error_response(user_prompt, str(e))
    
    def get_search_results_with_details(self, user_prompt: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Enhanced search function that ensures all required fields are present.
        
        Returns:
            Results with frame_id, clip_id, frame_path, clip_path, caption as specified
        """
        results = self.search_surveillance_footage(user_prompt, session_id)
        
        # Ensure all results have the required fields
        video_response = results.get('video_search_response', {})
        search_results = video_response.get('results', [])
        
        enhanced_results = []
        for result in search_results:
            enhanced_result = {
                'frame_id': result.get('frame_id', ''),
                'clip_id': result.get('clip_id', ''), 
                'frame_path': result.get('frame_url', ''),  # Map frame_url to frame_path
                'clip_path': result.get('clip_path', ''),
                'caption': result.get('caption', ''),
                'confidence_score': result.get('score', 0.0),
                'match_percentage': result.get('match_percentage', 0.0)
            }
            enhanced_results.append(enhanced_result)
        
        # Update the results structure
        results['video_search_response']['results'] = enhanced_results
        
        return results
    
    def _format_semantic_results_to_api(self, query: str, results: List[Dict]) -> Dict[str, Any]:
        """Format semantic search results to match required API structure."""
        formatted_results = []
        
        for result in results:
            formatted_result = {
                'frame_id': result.get('frame_id', ''),
                'clip_id': result.get('clip_id', ''),
                'clip_path': result.get('clip_path', ''),
                'frame_url': result.get('frame_path', ''),  # Map frame_path to frame_url for API
                'caption': result.get('caption', ''),
                'score': result.get('confidence_score', 0.0),
                'match_percentage': result.get('confidence_percentage', 0.0)  # Use confidence_percentage
            }
            formatted_results.append(formatted_result)
        
        return {
            'session_id': '',
            'inputs': {'text': query},
            'variables': {},
            'video_search_response': {
                'results': formatted_results
            }
        }
    
    def _format_search_results(self, query: str, results: List[Dict]) -> Dict[str, Any]:
        """Format search results to match required API structure."""
        formatted_results = []
        
        for result in results:
            formatted_result = {
                'frame_id': result.get('frame_id', ''),
                'clip_id': result.get('clip_id', ''),
                'clip_path': result.get('clip_path', ''),
                'frame_url': result.get('frame_path', ''),  # Map frame_path to frame_url for API
                'caption': result.get('caption', ''),
                'score': result.get('confidence_score', 0.0),
                'match_percentage': result.get('confidence_score', 0.0) * 100
            }
            formatted_results.append(formatted_result)
        
        return {
            'session_id': '',
            'inputs': {'text': query},
            'variables': {},
            'video_search_response': {
                'results': formatted_results
            }
        }
    
    def _format_error_response(self, query: str, error_msg: str) -> Dict[str, Any]:
        """Format error response."""
        return {
            'session_id': '',
            'inputs': {'text': query},
            'variables': {},
            'error': error_msg,
            'video_search_response': {
                'results': []
            }
        }
    
    def demonstrate_step3_functionality(self):
        """Demonstrate Step 3 functionality with example queries."""
        print("🎯 DEMONSTRATING STEP 3: USER SEARCH FUNCTION")
        print("=" * 50)
        print("Testing search function with >50% confidence threshold")
        print()
        
        # Test queries as specified by user
        test_queries = [
            "find a girl in blue dress",
            "person with weapon knife", 
            "surveillance scene monitoring",
            "security camera footage"
        ]
        
        results_summary = {}
        
        for i, query in enumerate(test_queries, 1):
            print(f"🔍 Test Query {i}: '{query}'")
            print("-" * 40)
            
            # Perform search
            results = self.search_surveillance_footage(query)
            
            # Extract results
            video_response = results.get('video_search_response', {})
            search_results = video_response.get('results', [])
            
            results_summary[query] = {
                'count': len(search_results),
                'results': search_results[:2]  # First 2 results for summary
            }
            
            # Show results in required format
            if search_results:
                print(f"📊 Found {len(search_results)} results:")
                
                for j, result in enumerate(search_results[:3], 1):  # Show top 3
                    print(f"   Result {j}:")
                    print(f"     Frame ID: {result.get('frame_id', 'N/A')}")
                    print(f"     Clip ID: {result.get('clip_id', 'N/A')}")
                    print(f"     Frame URL: {result.get('frame_url', '')}")
                    print(f"     Clip Path: {result.get('clip_path', '')}")
                    print(f"     Caption: {result.get('caption', '')[:50]}...")
                    print(f"     Score: {result.get('score', 0.0):.3f}")
                    print(f"     Match %: {result.get('match_percentage', 0.0):.1f}%")
                    print()
            else:
                print("   No results found above 50% confidence threshold")
            
            print()
        
        # Summary
        total_results = sum(r['count'] for r in results_summary.values())
        successful_queries = len([r for r in results_summary.values() if r['count'] > 0])
        
        print("📋 STEP 3 SUMMARY:")
        print(f"   Queries tested: {len(test_queries)}")
        print(f"   Successful queries: {successful_queries}")
        print(f"   Total results: {total_results}")
        print(f"   Success rate: {(successful_queries/len(test_queries))*100:.1f}%")
        
        return results_summary


def main():
    """Main demonstration of the user search function."""
    print("🚀 USER SEARCH FUNCTION - STEP 3 IMPLEMENTATION")
    print("=" * 55)
    print("This function implements the exact requirements from Step 3:")
    print("- Takes user prompt as input")
    print("- Calls search API internally")
    print("- Matches embeddings with stored captions") 
    print("- Returns results with >50% confidence")
    print("- Provides frame_id, clip_id, paths, and caption")
    print()
    
    # Initialize search function with 50% confidence threshold
    search_function = UserSearchFunction(confidence_threshold=0.5)
    
    # Demonstrate functionality
    results = search_function.demonstrate_step3_functionality()
    
    print("✅ Step 3 user search function ready for integration!")
    
    return results

if __name__ == "__main__":
    main()

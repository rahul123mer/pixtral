#!/usr/bin/env python3
"""
Semantic Search REST API for Pixtral Surveillance System
Provides REST endpoints for semantic similarity search
"""

import os
import sys
from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
from typing import Dict, Any

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from semantic_search_service import SemanticSearchService
from session_based_search_service import SessionBasedSearchService

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for web frontend

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('semantic_search_api.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Initialize search services
try:
    semantic_service = SemanticSearchService(confidence_threshold=0.6)
    session_service = SessionBasedSearchService(confidence_threshold=0.6)
    logger.info("✅ Semantic & Session-Based Search APIs initialized successfully")
except Exception as e:
    logger.error(f"❌ Failed to initialize Search Services: {e}")
    semantic_service = None
    session_service = None

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'semantic_search_api',
        'semantic_service_available': semantic_service is not None,
        'session_service_available': session_service is not None
    })

@app.route('/search/session', methods=['POST'])
def session_search():
    """
    Session-based search endpoint that stores first query results and filters on subsequent queries
    
    Expected JSON payload or Form data:
    {
        "text": "find a girl in blue dress",
        "session_id": "user_session_123"
    }
    
    Behavior:
    - First query with session_id: Searches entire database, stores results for session
    - Subsequent queries with same session_id: Filters stored session results
    - Always returns same API format
    """
    try:
        if not session_service:
            return jsonify({
                'success': False,
                'error': 'Session-based search service not available'
            }), 503
        
        # Handle both JSON and form data
        if request.is_json:
            data = request.get_json()
            text_query = data.get('text', '').strip()
            session_id = data.get('session_id', '').strip()
        else:
            # Form data (external API format)
            text_query = request.form.get('text', '').strip()
            session_id = request.form.get('session_id', '').strip()
        
        if not text_query:
            return jsonify({
                'success': False,
                'error': 'Text query is required'
            }), 400
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': 'Session ID is required for session-based search'
            }), 400
        
        logger.info(f"Session search request: '{text_query}' for session '{session_id}'")
        
        # Perform session-based search
        results = session_service.session_search(
            text_query=text_query,
            session_id=session_id,
            top_k=50
        )
        
        logger.info(f"Session search completed for: '{text_query}' in session '{session_id}'")
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Error in session search endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/search/session/<session_id>/clear', methods=['DELETE'])
def clear_session(session_id: str):
    """Clear all data for a specific session."""
    try:
        if not session_service:
            return jsonify({
                'success': False,
                'error': 'Session-based search service not available'
            }), 503
        
        success = session_service.clear_session(session_id)
        
        if success:
            logger.info(f"Session {session_id} cleared successfully")
            return jsonify({
                'success': True,
                'message': f'Session {session_id} cleared successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': f'Failed to clear session {session_id}'
            }), 500
        
    except Exception as e:
        logger.error(f"Error clearing session {session_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/search/session/<session_id>/info', methods=['GET'])
def get_session_info(session_id: str):
    """Get information about a specific session."""
    try:
        if not session_service:
            return jsonify({
                'success': False,
                'error': 'Session-based search service not available'
            }), 503
        
        session_info = session_service.get_session_info(session_id)
        
        if session_info:
            return jsonify({
                'success': True,
                'session_info': session_info
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Session {session_id} not found'
            }), 404
        
    except Exception as e:
        logger.error(f"Error getting session info for {session_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/search', methods=['POST'])
def semantic_search():
    """
    Semantic search endpoint
    
    Expected JSON payload:
    {
        "query": "find a girl in blue dress",
        "confidence_threshold": 0.6,  // optional, default 0.6
        "top_k": 10,                  // optional, default 10
        "session_id": "session123"    // optional for external API
    }
    """
    try:
        if not semantic_service:
            return jsonify({
                'success': False,
                'error': 'Semantic search service not available'
            }), 503
        
        # Parse request data
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        # Extract parameters
        query = data.get('query', '').strip()
        if not query:
            return jsonify({
                'success': False,
                'error': 'Query parameter is required'
            }), 400
        
        confidence_threshold = data.get('confidence_threshold', 0.6)
        top_k = data.get('top_k', 10)
        
        # Validate parameters
        if not (0.0 <= confidence_threshold <= 1.0):
            return jsonify({
                'success': False,
                'error': 'Confidence threshold must be between 0.0 and 1.0'
            }), 400
        
        if not (1 <= top_k <= 100):
            return jsonify({
                'success': False,
                'error': 'top_k must be between 1 and 100'
            }), 400
        
        logger.info(f"Semantic search request: '{query}' (confidence: {confidence_threshold}, top_k: {top_k})")
        
        # Update service confidence threshold if different
        semantic_service.confidence_threshold = confidence_threshold
        
        # Perform semantic search
        results = semantic_service.semantic_search(query, top_k)
        
        logger.info(f"Search completed: {results.get('results_found', 0)} results found")
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Error in semantic search endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/search/combined', methods=['POST'])
def combined_search():
    """
    Combined search endpoint (external API + local semantic search)
    
    Expected JSON payload:
    {
        "query": "find a girl in blue dress",
        "session_id": "dbweFBARFKVSNDKBAKDNVA",  // required for external API
        "confidence_threshold": 0.6,              // optional, default 0.6
        "top_k": 10                               // optional, default 10
    }
    """
    try:
        if not semantic_service:
            return jsonify({
                'success': False,
                'error': 'Semantic search service not available'
            }), 503
        
        # Parse request data
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        # Extract parameters
        query = data.get('query', '').strip()
        session_id = data.get('session_id', '').strip()
        
        if not query:
            return jsonify({
                'success': False,
                'error': 'Query parameter is required'
            }), 400
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': 'Session ID is required for external API call'
            }), 400
        
        confidence_threshold = data.get('confidence_threshold', 0.6)
        top_k = data.get('top_k', 10)
        
        # Validate parameters
        if not (0.0 <= confidence_threshold <= 1.0):
            return jsonify({
                'success': False,
                'error': 'Confidence threshold must be between 0.0 and 1.0'
            }), 400
        
        logger.info(f"Combined search request: '{query}' (session: {session_id})")
        
        # Update service confidence threshold
        semantic_service.confidence_threshold = confidence_threshold
        
        # Perform combined search
        results = semantic_service.search_with_external_api(query, session_id)
        
        logger.info(f"Combined search completed for query: '{query}'")
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Error in combined search endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/search/simple', methods=['POST'])
def simple_search():
    """
    Simplified search endpoint that matches the user's exact requirements
    
    Expected form data or JSON:
    - text: search query (e.g., "find a girl in blue dress")
    - session_id: optional session ID
    
    Returns results with frame_id, clip_id, paths, and captions for matches > 60%
    """
    try:
        if not semantic_service:
            return jsonify({
                'success': False,
                'error': 'Semantic search service not available'
            }), 503
        
        # Handle both JSON and form data
        if request.is_json:
            data = request.get_json()
            query = data.get('text', '').strip()
            session_id = data.get('session_id', 'default_session')
        else:
            query = request.form.get('text', '').strip()
            session_id = request.form.get('session_id', 'default_session')
        
        if not query:
            return jsonify({
                'success': False,
                'error': 'text parameter is required'
            }), 400
        
        logger.info(f"Simple search request: '{query}'")
        
        # Set confidence threshold to 60% as per user requirement
        semantic_service.confidence_threshold = 0.6
        
        # Perform semantic search
        search_results = semantic_service.semantic_search(query, top_k=50)
        
        if not search_results['success']:
            return jsonify({
                'success': False,
                'error': search_results.get('error', 'Search failed')
            }), 500
        
        # Format results according to user requirements
        formatted_results = []
        for result in search_results['results']:
            # Only include results with confidence > 60%
            if result['confidence_percentage'] > 60.0:
                formatted_result = {
                    'frame_id': result['frame_id'],
                    'clip_id': result['clip_id'],
                    'frame_path': result['frame_path'],
                    'clip_path': result['clip_path'],
                    'caption': result['caption'],  # Optional description as requested
                    'confidence_percentage': round(result['confidence_percentage'], 2),
                    'camera_id': result['camera_id'],
                    'detection_type': result['detection_type']
                }
                formatted_results.append(formatted_result)
        
        # Sort by confidence (highest first)
        formatted_results.sort(key=lambda x: x['confidence_percentage'], reverse=True)
        
        response = {
            'success': True,
            'session_id': session_id,
            'query': query,
            'confidence_threshold': 60.0,
            'total_results': len(formatted_results),
            'results': formatted_results
        }
        
        logger.info(f"Simple search completed: {len(formatted_results)} results above 60% confidence")
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error in simple search endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/search/external-format', methods=['POST'])
def external_format_search():
    """
    Search endpoint that mimics the external API format
    Accepts the same form data as the external API
    """
    try:
        if not semantic_service:
            return jsonify({
                'success': False,
                'error': 'Semantic search service not available'
            }), 503
        
        # Extract form data (same as external API)
        session_id = request.form.get('session_id', 'default_session')
        text = request.form.get('text', '').strip()
        time_range = request.form.get('time_range', '')
        client = request.form.get('client', '')
        date_range = request.form.get('date_range', '')
        module = request.form.get('module', '')
        person_name = request.form.get('person_name', '')
        vertical = request.form.get('vertical', '')
        
        if not text:
            return jsonify({
                'success': False,
                'error': 'text parameter is required'
            }), 400
        
        logger.info(f"External format search: '{text}' (session: {session_id})")
        
        # Set 60% confidence threshold
        semantic_service.confidence_threshold = 0.6
        
        # Perform semantic search
        search_results = semantic_service.semantic_search(text, top_k=50)
        
        if not search_results['success']:
            return jsonify({
                'success': False,
                'error': search_results.get('error', 'Search failed')
            }), 500
        
        # Format results to match external API response structure
        video_search_results = []
        for result in search_results['results']:
            if result['confidence_percentage'] > 60.0:
                formatted_result = {
                    'clip_path': result['clip_path'] or '',
                    'frame_url': result['frame_path'] or '',
                    'caption': result['caption'] or '',
                    'score': result['confidence_score'],
                    'match_percentage': result['confidence_percentage'],
                    # Additional fields for our system
                    'frame_id': result['frame_id'],
                    'clip_id': result['clip_id'],
                    'camera_id': result['camera_id'],
                    'detection_type': result['detection_type']
                }
                video_search_results.append(formatted_result)
        
        # Sort by match percentage (highest first)
        video_search_results.sort(key=lambda x: x['match_percentage'], reverse=True)
        
        # Create response in external API format
        response = {
            'session_id': session_id,
            'inputs': {
                'text': text,
                'image': None,
                'audio': None,
                'audio_transcription': None,
                'image_path': None
            },
            'variables': {
                'location': '',
                'date': None,
                'time': None,
                'appearance': '',
                'activity': '',
                'output_type': ''
            },
            'first_query': None,
            'final_query': None,
            'followup_prompt': 'Results found using semantic similarity search on stored surveillance captions.',
            'video_search_response': {
                'results': video_search_results
            }
        }
        
        logger.info(f"External format search completed: {len(video_search_results)} results above 60%")
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error in external format search: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get statistics about stored captions and embeddings."""
    try:
        if not semantic_service:
            return jsonify({
                'success': False,
                'error': 'Semantic search service not available'
            }), 503
        
        # Get stored captions count
        stored_captions = semantic_service.get_stored_captions_with_embeddings()
        
        return jsonify({
            'success': True,
            'total_captions_with_embeddings': len(stored_captions),
            'confidence_threshold': semantic_service.confidence_threshold,
            'embedding_model': 'all-MiniLM-L6-v2'
        })
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Semantic Search REST API')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to (default: 5000)')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    if semantic_service:
        logger.info(f"🚀 Starting Semantic Search API on {args.host}:{args.port}")
        logger.info(f"📊 Confidence threshold: {semantic_service.confidence_threshold*100}%")
        
        print("\n" + "="*60)
        print("🔍 SEMANTIC SEARCH API - READY FOR REQUESTS")
        print("="*60)
        print(f"🌐 API URL: http://{args.host}:{args.port}")
        print("\n📋 Available Endpoints:")
        print(f"   POST /search/session")
        print(f"        - 🆕 SESSION-BASED SEARCH (progressive filtering)")
        print(f"        - First query: searches database, stores results")
        print(f"        - Subsequent queries: filters stored results")
        print(f"   POST /search/simple")
        print(f"        - Simple search (matches your requirements)")
        print(f"        - Form data: text='find a girl in blue dress'")
        print(f"   POST /search/external-format") 
        print(f"        - External API compatible format")
        print(f"   POST /search")
        print(f"        - Full semantic search with JSON")
        print(f"   DELETE /search/session/<session_id>/clear")
        print(f"        - Clear session data")
        print(f"   GET  /search/session/<session_id>/info")
        print(f"        - Get session information")
        print(f"   GET  /health")
        print(f"        - Health check")
        print(f"   GET  /stats")
        print(f"        - API statistics")
        print("\n💡 Example curl command:")
        print(f"curl -X POST http://localhost:{args.port}/search/simple \\")
        print("     -F 'text=find a girl in blue dress' \\")
        print("     -F 'session_id=test123'")
        print("="*60)
        
        app.run(
            host=args.host,
            port=args.port,
            debug=args.debug,
            threaded=True
        )
    else:
        logger.error("❌ Cannot start API: Semantic Search Service initialization failed")
        sys.exit(1)

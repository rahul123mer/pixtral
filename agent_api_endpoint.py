#!/usr/bin/env python3
"""
Agent API Endpoint for External Agent Integration
Handles payloads from external agents with concatenated text for session-based search
"""

import os
import sys
import json
import logging
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify
from flask_cors import CORS

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from session_based_search_service import SessionBasedSearchService

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize search service
search_service = None

try:
    search_service = SessionBasedSearchService(confidence_threshold=0.5)
    logger.info("✅ Agent API initialized successfully")
except Exception as e:
    logger.error(f"❌ Failed to initialize search service: {e}")

class AgentAPIHandler:
    """Handles API requests from external agents with concatenated text logic."""
    
    def __init__(self, search_service):
        self.search_service = search_service
        self.logger = logging.getLogger(__name__)
    
    def process_agent_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process request from external agent.
        
        Handles concatenated text in subsequent requests:
        - First request: "find a girl in blue dress"
        - Second request: "find a girl in blue dress find a girl in red dress"
        
        Args:
            payload: Agent request payload
            
        Returns:
            Formatted response with video_search_response structure
        """
        try:
            # Extract required fields
            session_id = payload.get('session_id', '')
            inputs = payload.get('inputs', {})
            text_query = inputs.get('text', '').strip()
            variables = payload.get('variables', {})
            vertical = payload.get('Vertical', '')
            summary_message = payload.get('summary_message', '')
            
            if not session_id:
                return self._format_error_response("Session ID is required", payload)
            
            if not text_query:
                return self._format_error_response("Text query is required", payload)
            
            self.logger.info(f"Processing agent request for session: {session_id}")
            self.logger.info(f"Text query: {text_query[:100]}...")
            
            # Check if this is a subsequent request (concatenated text)
            processed_text = self._process_concatenated_text(text_query, session_id)
            
            # Perform session-based search
            search_results = self.search_service.session_search(
                processed_text, 
                session_id,
                top_k=50
            )
            
            # Format response for agent
            formatted_response = self._format_agent_response(
                payload, 
                search_results,
                processed_text
            )
            
            self.logger.info(f"Agent request completed for session: {session_id}")
            return formatted_response
            
        except Exception as e:
            self.logger.error(f"Error processing agent request: {e}")
            return self._format_error_response(str(e), payload)
    
    def _process_concatenated_text(self, text_query: str, session_id: str) -> str:
        """
        Process concatenated text for subsequent requests.
        
        For concatenated text like "find a girl in blue dress find a girl in red dress",
        we want to use the most recent part for semantic search while maintaining
        session context.
        
        Args:
            text_query: Full concatenated text
            session_id: Session identifier
            
        Returns:
            Processed text for search
        """
        try:
            # Check if session exists (indicates subsequent request)
            session_info = self.search_service.get_session_info(session_id)
            
            if session_info and session_info.get('query_count', 0) > 0:
                # This is a subsequent request with concatenated text
                previous_query = session_info.get('last_query', '')
                
                if previous_query and text_query.startswith(previous_query):
                    # Extract the new part after the previous query
                    new_part = text_query[len(previous_query):].strip()
                    
                    if new_part:
                        self.logger.info(f"Detected concatenated text. New part: {new_part[:50]}...")
                        return new_part
                    else:
                        # Same query as before, use full text
                        return text_query
                else:
                    # Different concatenation pattern, use full text
                    return text_query
            else:
                # First request, use full text
                return text_query
                
        except Exception as e:
            self.logger.warning(f"Error processing concatenated text: {e}")
            return text_query
    
    def _format_agent_response(self, original_payload: Dict[str, Any], 
                             search_results: Dict[str, Any], 
                             processed_text: str) -> Dict[str, Any]:
        """
        Format response for external agent.
        
        Maintains the expected structure while including search results.
        """
        # Extract search results
        video_response = search_results.get('video_search_response', {})
        results = video_response.get('results', [])
        session_metadata = search_results.get('session_metadata', {})
        
        # Build response
        response = {
            "session_id": original_payload.get('session_id', ''),
            "inputs": original_payload.get('inputs', {}),
            "variables": original_payload.get('variables', {}),
            "Vertical": original_payload.get('Vertical', ''),
            "summary_message": original_payload.get('summary_message', ''),
            "processed_query": processed_text,
            "session_metadata": {
                "search_type": session_metadata.get('search_type', ''),
                "query_count": session_metadata.get('query_count', 0),
                "processing_method": "concatenated_text_handling"
            },
            "video_search_response": {
                "results": results,
                "total_results": len(results),
                "confidence_threshold": 50.0
            },
            "status": "success" if results else "no_results"
        }
        
        return response
    
    def _format_error_response(self, error_message: str, 
                             original_payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """Format error response for agent."""
        payload = original_payload or {}
        
        return {
            "session_id": payload.get('session_id', ''),
            "inputs": payload.get('inputs', {}),
            "variables": payload.get('variables', {}),
            "Vertical": payload.get('Vertical', ''),
            "summary_message": "Error occurred during processing",
            "error": error_message,
            "video_search_response": {
                "results": [],
                "total_results": 0
            },
            "status": "error"
        }

# Initialize handler
api_handler = AgentAPIHandler(search_service) if search_service else None

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'Agent API Endpoint',
        'search_service': 'available' if search_service else 'unavailable'
    })

@app.route('/agent/search', methods=['POST'])
def agent_search():
    """
    Main endpoint for external agent requests.
    
    Expected payload structure:
    {
        "session_id": "defrebdfsgdfhnbxzdfsvgdf",
        "inputs": {
            "text": "find a girl in blue dress",
            "image": null,
            "audio": null,
            "audio_transcription": null,
            "image_path": null
        },
        "variables": {
            "location": "",
            "date": null,
            "time": null,
            "appearance": "",
            "activity": "",
            "output_type": ""
        },
        "Vertical": "School",
        "summary_message": "Processing now. I'll notify you as soon as relevant footage is found."
    }
    """
    try:
        if not api_handler:
            return jsonify({
                'error': 'Search service not available',
                'status': 'service_unavailable'
            }), 503
        
        # Get JSON payload
        payload = request.get_json()
        
        if not payload:
            return jsonify({
                'error': 'JSON payload required',
                'status': 'bad_request'
            }), 400
        
        # Process the request
        response = api_handler.process_agent_request(payload)
        
        # Return appropriate status code
        if response.get('status') == 'error':
            return jsonify(response), 400
        elif response.get('status') == 'no_results':
            return jsonify(response), 200  # Still success, just no results
        else:
            return jsonify(response), 200
            
    except Exception as e:
        logger.error(f"Error in agent search endpoint: {e}")
        return jsonify({
            'error': str(e),
            'status': 'internal_error'
        }), 500

@app.route('/agent/session/<session_id>/info', methods=['GET'])
def get_session_info(session_id):
    """Get information about a specific session."""
    try:
        if not search_service:
            return jsonify({'error': 'Search service not available'}), 503
        
        session_info = search_service.get_session_info(session_id)
        
        if session_info:
            return jsonify({
                'session_id': session_id,
                'session_info': session_info,
                'status': 'found'
            })
        else:
            return jsonify({
                'session_id': session_id,
                'status': 'not_found'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting session info: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/agent/session/<session_id>/clear', methods=['DELETE'])
def clear_session(session_id):
    """Clear a specific session."""
    try:
        if not search_service:
            return jsonify({'error': 'Search service not available'}), 503
        
        success = search_service.clear_session(session_id)
        
        return jsonify({
            'session_id': session_id,
            'cleared': success,
            'status': 'success' if success else 'not_found'
        })
        
    except Exception as e:
        logger.error(f"Error clearing session: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🤖 AGENT API ENDPOINT FOR EXTERNAL INTEGRATION")
    print("=" * 50)
    print("🔧 Service: Agent API for concatenated text handling")
    print("🌐 Endpoints:")
    print("   POST /agent/search - Main search endpoint")
    print("   GET  /agent/session/<id>/info - Session info")
    print("   DELETE /agent/session/<id>/clear - Clear session")
    print("   GET  /health - Health check")
    print()
    print("📋 Expected Payload Format:")
    print(json.dumps({
        "session_id": "defrebdfsgdfhnbxzdfsvgdf",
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
    }, indent=2))
    
    print()
    print("🚀 Starting Agent API server...")
    app.run(host='0.0.0.0', port=5001, debug=False)

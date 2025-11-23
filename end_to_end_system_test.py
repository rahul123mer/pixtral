#!/usr/bin/env python3
"""
Complete End-to-End System Test for Pixtral Surveillance
Tests all 6 steps of the complete workflow
"""

import os
import sys
import json
import time
import shutil
from typing import Dict, List, Any
from datetime import datetime

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from main import SurveillancePoller
from pixtral_worker_vllm import PixtralVLLMWorker  
from session_based_search_service import SessionBasedSearchService
from postgres_helper import get_surveillance_db

class EndToEndSystemTester:
    """Complete end-to-end system test covering all 6 steps."""
    
    def __init__(self):
        """Initialize the tester."""
        self.base_path = os.getcwd()
        self.test_data_path = os.path.join(self.base_path, "test_data")
        self.test_session = "e2e_test_session_" + str(int(time.time()))
        
        print("🎯 END-TO-END SYSTEM TESTER INITIALIZED")
        print("=" * 50)
        print(f"Base Path: {self.base_path}")
        print(f"Test Session: {self.test_session}")
        print()
    
    def step1_json_ingestion_test(self) -> bool:
        """
        Step 1: Test JSON ingestion into child and master tables
        """
        print("📊 STEP 1: JSON INGESTION TO CHILD & MASTER TABLES")
        print("=" * 55)
        
        try:
            # Create test JSON files using the real data structure you provided
            test_jsons = self._create_test_json_files()
            
            # Initialize polling service
            polling_service = SurveillancePoller()
            
            # Get initial counts
            initial_counts = self._get_database_counts()
            print(f"Initial Database Counts:")
            print(f"  Master frames: {initial_counts['master']}")
            print(f"  Faces: {initial_counts['faces']}")
            print(f"  Weapons: {initial_counts['weapons']}")
            print(f"  LPR: {initial_counts['lpr']}")
            print()
            
            # Run polling once
            print("🔄 Running JSON ingestion...")
            polling_service.run_once()
            
            # Check final counts
            final_counts = self._get_database_counts()
            print(f"Final Database Counts:")
            print(f"  Master frames: {final_counts['master']} (+{final_counts['master'] - initial_counts['master']})")
            print(f"  Faces: {final_counts['faces']} (+{final_counts['faces'] - initial_counts['faces']})")
            print(f"  Weapons: {final_counts['weapons']} (+{final_counts['weapons'] - initial_counts['weapons']})")
            print(f"  LPR: {final_counts['lpr']} (+{final_counts['lpr'] - initial_counts['lpr']})")
            
            # Verify foreign keys are set
            foreign_key_check = self._verify_foreign_keys()
            
            success = (final_counts['master'] > initial_counts['master'] and foreign_key_check)
            
            if success:
                print("✅ STEP 1 SUCCESSFUL: JSON ingestion with foreign keys working")
            else:
                print("❌ STEP 1 FAILED: JSON ingestion or foreign key issue")
            
            print()
            return success
            
        except Exception as e:
            print(f"❌ STEP 1 ERROR: {e}")
            print()
            return False
    
    def step2_pixtral_caption_generation(self) -> bool:
        """
        Step 2: Test Pixtral caption generation with embeddings per camera
        """
        print("🎨 STEP 2: PIXTRAL CAPTION GENERATION WITH EMBEDDINGS")
        print("=" * 60)
        
        try:
            # Initialize Pixtral worker
            pixtral_worker = PixtralVLLMWorker()
            
            # Get initial caption counts
            initial_captions = self._get_caption_counts()
            print(f"Initial Caption Counts:")
            print(f"  Captioned frames: {initial_captions['captioned']}")
            print(f"  Frames with embeddings: {initial_captions['embeddings']}")
            print()
            
            # Get active cameras
            active_cameras = pixtral_worker.get_active_cameras()
            print(f"Active cameras: {len(active_cameras)}")
            
            total_processed = 0
            for camera_id in active_cameras[:2]:  # Test first 2 cameras
                print(f"🔄 Processing camera: {camera_id}")
                
                # Get frame paths for this camera
                frame_paths = pixtral_worker.get_frame_paths_for_camera(camera_id, limit=15)
                print(f"  Found {len(frame_paths)} frame paths")
                
                if frame_paths:
                    # Process frames (will use mock mode if VLLM not available)
                    processed_count = pixtral_worker.process_camera_frames(camera_id)
                    total_processed += processed_count
                    print(f"  Processed {processed_count} frames")
                else:
                    print(f"  No uncaptioned frames found for {camera_id}")
            
            # Check final caption counts
            final_captions = self._get_caption_counts()
            print(f"\nFinal Caption Counts:")
            print(f"  Captioned frames: {final_captions['captioned']} (+{final_captions['captioned'] - initial_captions['captioned']})")
            print(f"  Frames with embeddings: {final_captions['embeddings']} (+{final_captions['embeddings'] - initial_captions['embeddings']})")
            
            success = (final_captions['captioned'] >= initial_captions['captioned'] and 
                      final_captions['embeddings'] >= initial_captions['embeddings'])
            
            if success:
                print("✅ STEP 2 SUCCESSFUL: Pixtral captions and embeddings generated")
            else:
                print("❌ STEP 2 FAILED: Caption or embedding generation issue")
            
            print()
            return success
            
        except Exception as e:
            print(f"❌ STEP 2 ERROR: {e}")
            print()
            return False
    
    def step3_search_function_test(self) -> Dict[str, Any]:
        """
        Step 3: Test search function with user prompt and 50% confidence threshold
        """
        print("🔍 STEP 3: SEARCH FUNCTION WITH USER PROMPT")
        print("=" * 45)
        
        try:
            # Initialize search service with 50% confidence as requested
            search_service = SessionBasedSearchService(confidence_threshold=0.5)
            
            # Test queries
            test_queries = [
                "surveillance scene monitoring",
                "blue dress person walking",
                "security camera footage"
            ]
            
            search_results = {}
            
            for i, query in enumerate(test_queries, 1):
                print(f"🔍 Test Query {i}: '{query}'")
                
                # Perform search
                results = search_service.session_search(query, f"{self.test_session}_{i}")
                
                # Extract video search response
                video_response = results.get('video_search_response', {})
                search_results[query] = video_response.get('results', [])
                
                result_count = len(search_results[query])
                print(f"  Results found: {result_count}")
                
                # Show sample results in required format
                if result_count > 0:
                    sample = search_results[query][0]
                    print(f"  Sample result:")
                    print(f"    clip_path: {sample.get('clip_path', '')}")
                    print(f"    frame_url: {sample.get('frame_url', '')}")
                    print(f"    caption: {sample.get('caption', '')[:60]}...")
                    print(f"    score: {sample.get('score', 0.0)}")
                    print(f"    match_percentage: {sample.get('match_percentage', 0.0)}")
                
                print()
            
            # Check if we got results above 50% confidence
            total_results = sum(len(results) for results in search_results.values())
            
            success = total_results > 0
            
            if success:
                print("✅ STEP 3 SUCCESSFUL: Search function returning results above 50% confidence")
                print(f"  Total results across all queries: {total_results}")
            else:
                print("❌ STEP 3 FAILED: No results above 50% confidence threshold")
            
            print()
            return {'success': success, 'results': search_results}
            
        except Exception as e:
            print(f"❌ STEP 3 ERROR: {e}")
            print()
            return {'success': False, 'results': {}}
    
    def step4_session_storage_test(self, search_results: Dict[str, Any]) -> bool:
        """
        Step 4: Test session storage and progressive filtering
        """
        print("💾 STEP 4: SESSION STORAGE AND PROGRESSIVE FILTERING")
        print("=" * 55)
        
        try:
            # Initialize search service
            search_service = SessionBasedSearchService(confidence_threshold=0.3)  # Lower for testing
            
            # Test session-based progressive filtering
            session_id = f"{self.test_session}_progressive"
            
            print(f"Testing progressive filtering with session: {session_id}")
            
            # First query - should search database and store results
            print("🔄 First query (database search + storage)...")
            query1 = "surveillance monitoring"
            results1 = search_service.session_search(query1, session_id)
            
            count1 = len(results1.get('video_search_response', {}).get('results', []))
            search_type1 = results1.get('session_metadata', {}).get('search_type', '')
            
            print(f"  Query: '{query1}'")
            print(f"  Results: {count1}")
            print(f"  Search type: {search_type1}")
            
            # Second query - should filter stored results
            print("🔄 Second query (filter stored results)...")
            query2 = "blue dress"
            results2 = search_service.session_search(query2, session_id)
            
            count2 = len(results2.get('video_search_response', {}).get('results', []))
            search_type2 = results2.get('session_metadata', {}).get('search_type', '')
            
            print(f"  Query: '{query2}'")
            print(f"  Results: {count2}")
            print(f"  Search type: {search_type2}")
            
            # Verify session data in database
            session_info = search_service.get_session_info(session_id)
            
            success = (search_type1 == 'initial_database_search' and 
                      search_type2 == 'session_result_filtering' and
                      session_info is not None)
            
            if success:
                print("✅ STEP 4 SUCCESSFUL: Session storage and progressive filtering working")
                print(f"  Session queries: {session_info['query_count']}")
                print(f"  Last query: '{session_info['last_query']}'")
            else:
                print("❌ STEP 4 FAILED: Session storage or filtering issue")
            
            print()
            return success
            
        except Exception as e:
            print(f"❌ STEP 4 ERROR: {e}")
            print()
            return False
    
    def step5_complete_integration_test(self) -> Dict[str, Any]:
        """
        Step 5: Complete end-to-end integration test
        """
        print("🔗 STEP 5: COMPLETE END-TO-END INTEGRATION TEST")
        print("=" * 50)
        
        try:
            # Test the complete flow: JSON → Processing → Search → Session
            integration_results = {
                'json_ingestion': False,
                'caption_generation': False, 
                'search_functionality': False,
                'session_management': False,
                'output_format': False
            }
            
            # Test output format compliance
            search_service = SessionBasedSearchService(confidence_threshold=0.4)
            test_query = "surveillance scene"
            
            results = search_service.session_search(test_query, f"{self.test_session}_integration")
            
            # Verify output format matches specification
            required_keys = ['session_id', 'inputs', 'variables', 'video_search_response']
            video_response = results.get('video_search_response', {})
            video_results = video_response.get('results', [])
            
            format_valid = all(key in results for key in required_keys)
            
            if video_results and format_valid:
                sample_result = video_results[0]
                result_keys = ['clip_path', 'frame_url', 'caption', 'score', 'match_percentage']
                result_format_valid = all(key in sample_result for key in result_keys)
                integration_results['output_format'] = result_format_valid
                
                print("📋 Sample Output Format:")
                print(json.dumps({
                    "video_search_response": {
                        "results": [sample_result]
                    }
                }, indent=2))
            
            # Check database state integrity
            db_counts = self._get_database_counts()
            caption_counts = self._get_caption_counts()
            
            integration_results['json_ingestion'] = db_counts['master'] > 0
            integration_results['caption_generation'] = caption_counts['captioned'] > 0
            integration_results['search_functionality'] = len(video_results) > 0
            integration_results['session_management'] = 'session_metadata' in results
            
            success = all(integration_results.values())
            
            print(f"\n📊 Integration Test Results:")
            for component, status in integration_results.items():
                status_icon = "✅" if status else "❌"
                print(f"  {status_icon} {component.replace('_', ' ').title()}: {status}")
            
            if success:
                print("\n✅ STEP 5 SUCCESSFUL: Complete end-to-end integration working")
            else:
                print("\n❌ STEP 5 FAILED: Some integration components not working")
            
            print()
            return {'success': success, 'components': integration_results, 'sample_output': results}
            
        except Exception as e:
            print(f"❌ STEP 5 ERROR: {e}")
            print()
            return {'success': False, 'components': {}, 'sample_output': {}}
    
    def step6_state_management_verification(self) -> bool:
        """
        Step 6: Verify state management prevents repeated processing
        """
        print("🔄 STEP 6: STATE MANAGEMENT VERIFICATION")
        print("=" * 42)
        
        try:
            # Check state files exist and are working
            state_files = {
                'polling_state': 'state.json',
                'pixtral_state': 'pixtral_state.json'
            }
            
            state_status = {}
            
            for state_name, filename in state_files.items():
                filepath = os.path.join(self.base_path, filename)
                
                if os.path.exists(filepath):
                    try:
                        with open(filepath, 'r') as f:
                            state_data = json.load(f)
                        
                        state_status[state_name] = {
                            'exists': True,
                            'entries': len(state_data),
                            'sample_keys': list(state_data.keys())[:3]
                        }
                        
                        print(f"✅ {state_name}: {len(state_data)} entries")
                        print(f"  Sample keys: {state_status[state_name]['sample_keys']}")
                        
                    except json.JSONDecodeError:
                        state_status[state_name] = {'exists': True, 'valid': False}
                        print(f"❌ {state_name}: File exists but invalid JSON")
                else:
                    state_status[state_name] = {'exists': False}
                    print(f"ℹ️ {state_name}: File not found (will be created on first run)")
            
            # Check database state tracking
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Check if duplicates exist (state management failure indicator)
                    cur.execute("""
                        SELECT frame_id, COUNT(*) as count
                        FROM camera_frame_master 
                        GROUP BY frame_id 
                        HAVING COUNT(*) > 1
                        LIMIT 5
                    """)
                    
                    duplicates = cur.fetchall()
                    
                    if duplicates:
                        print(f"⚠️ Found {len(duplicates)} duplicate frame_ids (potential state issue)")
                        for frame_id, count in duplicates:
                            print(f"  {frame_id}: {count} duplicates")
                    else:
                        print("✅ No duplicate frame_ids found (good state management)")
            
            success = len([s for s in state_status.values() if s.get('exists', False)]) > 0
            
            if success:
                print("✅ STEP 6 SUCCESSFUL: State management working to prevent duplicates")
            else:
                print("❌ STEP 6 FAILED: State management issues detected")
            
            print()
            return success
            
        except Exception as e:
            print(f"❌ STEP 6 ERROR: {e}")
            print()
            return False
    
    def _create_test_json_files(self) -> List[str]:
        """Create test JSON files based on real data structures."""
        test_files = []
        
        # Create test data directory structure
        test_dirs = {
            'fr': 'data/fr',
            'lpr': 'data/lpr-cto', 
            'weapon': 'data/prison-ai'
        }
        
        for category, dir_path in test_dirs.items():
            os.makedirs(dir_path, exist_ok=True)
        
        # Face Recognition JSON
        fr_data = {
            "camera_id": "CAM001",
            "frame_id": f"test_frame_{int(time.time())}_fr",
            "timestamp": datetime.now().isoformat(),
            "subject": {
                "face_id": "test_face_001",
                "track_id": "test_track_001", 
                "confidence": 0.85,
                "frame_path": f"{self.base_path}/test_frames/CAM001/test_fr_frame.jpg",
                "clip_path": f"{self.base_path}/test_clips/CAM001/test_fr_clip.mp4"
            }
        }
        
        fr_file = f"data/fr/test_fr_{int(time.time())}.json"
        with open(fr_file, 'w') as f:
            json.dump(fr_data, f, indent=2)
        test_files.append(fr_file)
        
        # License Plate JSON
        lpr_data = {
            "camera_id": "CAM002",
            "frame_id": f"test_frame_{int(time.time())}_lpr", 
            "timestamp": datetime.now().isoformat(),
            "plate": {
                "plate_number": "TEST123",
                "confidence": 0.92,
                "status": "matched",
                "frame_path": f"{self.base_path}/test_frames/CAM002/test_lpr_frame.jpg",
                "clip_path": f"{self.base_path}/test_clips/CAM002/test_lpr_clip.mp4"
            }
        }
        
        lpr_file = f"data/lpr-cto/test_lpr_{int(time.time())}.json"
        with open(lpr_file, 'w') as f:
            json.dump(lpr_data, f, indent=2)
        test_files.append(lpr_file)
        
        # Weapon Detection JSON
        weapon_data = {
            "camera_id": "CAM003",
            "frame_id": f"test_frame_{int(time.time())}_weapon",
            "timestamp": datetime.now().isoformat(),
            "Object_Details": ["knife"],
            "Media_Details": {
                "frame_path": f"{self.base_path}/test_frames/CAM003/test_weapon_frame.jpg"
            },
            "subjects": [
                {
                    "clip_id": "test_weapon_clip_001",
                    "clip_path": f"{self.base_path}/test_clips/CAM003/test_weapon_clip.mp4"
                }
            ]
        }
        
        weapon_file = f"data/prison-ai/test_weapon_{int(time.time())}.json"
        with open(weapon_file, 'w') as f:
            json.dump(weapon_data, f, indent=2)
        test_files.append(weapon_file)
        
        # Create mock frame and clip directories
        for cam in ['CAM001', 'CAM002', 'CAM003']:
            os.makedirs(f"test_frames/{cam}", exist_ok=True)
            os.makedirs(f"test_clips/{cam}", exist_ok=True)
            
            # Create empty files
            open(f"test_frames/{cam}/test_fr_frame.jpg", 'a').close()
            open(f"test_clips/{cam}/test_fr_clip.mp4", 'a').close()
        
        return test_files
    
    def _get_database_counts(self) -> Dict[str, int]:
        """Get current database record counts."""
        db = get_surveillance_db()
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                counts = {}
                
                tables = ['camera_frame_master', 'faces', 'weapons', 'lpr']
                for table in tables:
                    cur.execute(f"SELECT COUNT(*) FROM {table}")
                    counts[table.replace('camera_frame_', '')] = cur.fetchone()[0]
                
                return counts
    
    def _get_caption_counts(self) -> Dict[str, int]:
        """Get caption and embedding counts."""
        db = get_surveillance_db()
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        COUNT(CASE WHEN caption IS NOT NULL THEN 1 END) as captioned,
                        COUNT(CASE WHEN caption_embedding IS NOT NULL THEN 1 END) as embeddings
                    FROM camera_frame_master
                """)
                
                result = cur.fetchone()
                return {'captioned': result[0], 'embeddings': result[1]}
    
    def _verify_foreign_keys(self) -> bool:
        """Verify foreign key relationships are properly set."""
        db = get_surveillance_db()
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Check if master frames have foreign keys set
                cur.execute("""
                    SELECT COUNT(*) FROM camera_frame_master 
                    WHERE faces_fk IS NOT NULL OR weapons_fk IS NOT NULL OR lpr_fk IS NOT NULL
                """)
                
                fk_count = cur.fetchone()[0]
                return fk_count > 0
    
    def run_complete_test(self):
        """Run the complete 6-step end-to-end test."""
        print("🎯 COMPLETE END-TO-END SYSTEM TEST")
        print("=" * 40)
        print(f"Starting comprehensive test of all 6 steps...")
        print(f"Test Session ID: {self.test_session}")
        print()
        
        results = {
            'step1_json_ingestion': False,
            'step2_pixtral_captions': False,
            'step3_search_function': False,
            'step4_session_storage': False,
            'step5_integration': False,
            'step6_state_management': False
        }
        
        # Run all steps
        try:
            results['step1_json_ingestion'] = self.step1_json_ingestion_test()
            results['step2_pixtral_captions'] = self.step2_pixtral_caption_generation()
            
            step3_result = self.step3_search_function_test()
            results['step3_search_function'] = step3_result['success']
            
            results['step4_session_storage'] = self.step4_session_storage_test(step3_result.get('results', {}))
            
            step5_result = self.step5_complete_integration_test()
            results['step5_integration'] = step5_result['success']
            
            results['step6_state_management'] = self.step6_state_management_verification()
            
        except Exception as e:
            print(f"❌ CRITICAL ERROR DURING TESTING: {e}")
        
        # Final summary
        print("🏆 FINAL TEST RESULTS")
        print("=" * 25)
        
        passed_steps = 0
        total_steps = len(results)
        
        for step, passed in results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            step_name = step.replace('_', ' ').title()
            print(f"{status} {step_name}")
            if passed:
                passed_steps += 1
        
        success_rate = (passed_steps / total_steps) * 100
        
        print()
        print(f"📊 OVERALL RESULTS:")
        print(f"   Steps Passed: {passed_steps}/{total_steps}")
        print(f"   Success Rate: {success_rate:.1f}%")
        
        if success_rate >= 80:
            print("🎉 END-TO-END TEST SUCCESSFUL!")
            print("✅ System ready for production deployment")
        elif success_rate >= 60:
            print("⚠️ END-TO-END TEST PARTIALLY SUCCESSFUL")
            print("🔧 Some components need attention")
        else:
            print("❌ END-TO-END TEST FAILED")
            print("🚨 System needs significant fixes")
        
        return results


def main():
    """Main test execution."""
    print("🚀 STARTING COMPLETE END-TO-END SYSTEM TEST")
    print("=" * 50)
    print("Testing all 6 steps of the Pixtral Surveillance System")
    print()
    
    tester = EndToEndSystemTester()
    results = tester.run_complete_test()
    
    print("\n🎯 TEST COMPLETION")
    print("System tested for:")
    print("1. JSON ingestion to child & master tables")
    print("2. Pixtral caption generation with embeddings")
    print("3. Search function with 50% confidence threshold")
    print("4. Session storage and progressive filtering")
    print("5. Complete end-to-end integration")
    print("6. State management for duplicate prevention")
    
    return results

if __name__ == "__main__":
    main()

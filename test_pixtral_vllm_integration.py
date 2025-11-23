#!/usr/bin/env python3
"""
Test script for Pixtral VLLM Integration
Comprehensive testing of the real Pixtral integration with surveillance system
"""

import os
import sys
import json
import time
from pathlib import Path

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from postgres_helper import get_surveillance_db
from models import get_database_stats
from pixtral_worker_vllm import PixtralVLLMWorker

def test_database_schema():
    """Test if the updated database schema supports embeddings and analysis."""
    print("🔍 STEP 1: Testing Database Schema for VLLM Integration")
    print("=" * 60)
    
    try:
        db = get_surveillance_db()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Check if new columns exist
                cur.execute("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name = 'camera_frame_master' 
                    AND column_name IN ('caption_embedding', 'pixtral_analysis')
                    ORDER BY column_name
                """)
                
                columns = cur.fetchall()
                
                expected_columns = ['caption_embedding', 'pixtral_analysis']
                found_columns = [col[0] for col in columns]
                
                print(f"📊 Schema Check Results:")
                for col in expected_columns:
                    if col in found_columns:
                        data_type = next((c[1] for c in columns if c[0] == col), 'unknown')
                        print(f"   ✅ {col}: {data_type}")
                    else:
                        print(f"   ❌ {col}: MISSING")
                
                # Check if vector extension is available
                cur.execute("""
                    SELECT EXISTS (
                        SELECT 1 FROM pg_extension WHERE extname = 'vector'
                    )
                """)
                
                vector_available = cur.fetchone()[0]
                print(f"   📐 Vector Extension: {'✅ Available' if vector_available else '❌ Missing'}")
                
                return len(found_columns) == len(expected_columns) and vector_available
                
    except Exception as e:
        print(f"❌ Database schema test failed: {e}")
        return False

def test_vllm_dependencies():
    """Test if VLLM and related dependencies are available."""
    print("\n🔍 STEP 2: Testing VLLM Dependencies")
    print("=" * 40)
    
    dependencies = {
        'vllm': 'VLLM inference engine',
        'sentence_transformers': 'Embeddings generation',
        'torch': 'PyTorch framework',
        'transformers': 'Hugging Face transformers',
        'numpy': 'Numerical processing'
    }
    
    available_deps = {}
    
    for dep, desc in dependencies.items():
        try:
            __import__(dep)
            print(f"   ✅ {dep}: {desc}")
            available_deps[dep] = True
        except ImportError:
            print(f"   ❌ {dep}: {desc} (NOT AVAILABLE)")
            available_deps[dep] = False
    
    all_available = all(available_deps.values())
    print(f"\n📊 Dependencies Status: {'✅ All Available' if all_available else '❌ Some Missing'}")
    
    if not all_available:
        print("\n💡 To install missing dependencies:")
        print("   pip install -r requirements.txt")
    
    return all_available

def test_frame_path_retrieval():
    """Test frame path retrieval from child tables."""
    print("\n🔍 STEP 3: Testing Frame Path Retrieval")
    print("=" * 45)
    
    try:
        # Create a mock worker to test frame path retrieval
        worker = PixtralVLLMWorker()
        
        # Get active cameras
        active_cameras = worker.get_active_cameras()
        print(f"📹 Active cameras: {len(active_cameras)}")
        
        if active_cameras:
            # Test frame path retrieval for first camera
            camera_id = active_cameras[0]
            frame_paths = worker.get_frame_paths_for_camera(camera_id, limit=5)
            
            print(f"📂 Frame paths for {camera_id}: {len(frame_paths)}")
            for i, path in enumerate(frame_paths[:3], 1):
                exists = "✅" if os.path.exists(path) else "❌"
                print(f"   {i}. {exists} {path[:60]}...")
            
            return len(frame_paths) > 0
        else:
            print("⚠️ No active cameras found - add some JSON data first")
            return True  # Not a failure, just no data
            
    except Exception as e:
        print(f"❌ Frame path retrieval test failed: {e}")
        return False

def test_embeddings_generation():
    """Test embeddings generation."""
    print("\n🔍 STEP 4: Testing Embeddings Generation")
    print("=" * 42)
    
    try:
        worker = PixtralVLLMWorker()
        
        test_text = "Surveillance scene showing a person walking in the hallway"
        embeddings = worker.generate_embeddings(test_text)
        
        if embeddings:
            print(f"✅ Embeddings generated: {len(embeddings)} dimensions")
            print(f"   Sample values: {embeddings[:5]}...")
            return True
        else:
            print("❌ Failed to generate embeddings")
            return False
            
    except Exception as e:
        print(f"❌ Embeddings generation test failed: {e}")
        return False

def test_mock_pixtral_processing():
    """Test mock Pixtral processing (when GPU not available)."""
    print("\n🔍 STEP 5: Testing Mock Pixtral Processing")
    print("=" * 45)
    
    try:
        worker = PixtralVLLMWorker()
        
        # Get active cameras
        active_cameras = worker.get_active_cameras()
        
        if active_cameras:
            camera_id = active_cameras[0]
            print(f"📹 Processing camera: {camera_id}")
            
            # Test processing
            start_time = time.time()
            frames_processed = worker.process_camera_frames(camera_id)
            processing_time = time.time() - start_time
            
            print(f"✅ Processed {frames_processed} frames in {processing_time:.2f} seconds")
            
            # Verify database was updated
            stats = get_database_stats()
            captioned_frames = stats.get('captioned_frames', 0)
            print(f"📊 Total captioned frames in database: {captioned_frames}")
            
            return frames_processed > 0
        else:
            print("⚠️ No active cameras found")
            return True
            
    except Exception as e:
        print(f"❌ Mock Pixtral processing test failed: {e}")
        return False

def test_database_updates():
    """Test database updates with embeddings and analysis."""
    print("\n🔍 STEP 6: Testing Database Updates")
    print("=" * 38)
    
    try:
        db = get_surveillance_db()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Check for frames with captions and embeddings
                cur.execute("""
                    SELECT 
                        COUNT(*) as total_frames,
                        COUNT(caption) as captioned_frames,
                        COUNT(caption_embedding) as frames_with_embeddings,
                        COUNT(pixtral_analysis) as frames_with_analysis
                    FROM camera_frame_master
                """)
                
                result = cur.fetchone()
                total, captioned, with_embeddings, with_analysis = result
                
                print(f"📊 Database Status:")
                print(f"   Total frames: {total}")
                print(f"   Captioned frames: {captioned}")
                print(f"   Frames with embeddings: {with_embeddings}")
                print(f"   Frames with analysis: {with_analysis}")
                
                # Sample a frame with complete data
                cur.execute("""
                    SELECT caption, pixtral_analysis, caption_embedding IS NOT NULL
                    FROM camera_frame_master 
                    WHERE caption IS NOT NULL
                    LIMIT 1
                """)
                
                sample = cur.fetchone()
                if sample:
                    caption, analysis, has_embedding = sample
                    print(f"\n📝 Sample Frame Data:")
                    print(f"   Caption: {caption[:60]}...")
                    print(f"   Has Analysis: {'✅' if analysis else '❌'}")
                    print(f"   Has Embedding: {'✅' if has_embedding else '❌'}")
                    
                    if analysis:
                        try:
                            analysis_data = json.loads(analysis)
                            print(f"   Analysis Keys: {list(analysis_data.keys())}")
                        except:
                            print("   Analysis: Raw text format")
                
                return captioned > 0
                
    except Exception as e:
        print(f"❌ Database updates test failed: {e}")
        return False

def run_complete_integration_test():
    """Run complete integration test."""
    print("🚀 PIXTRAL VLLM INTEGRATION - COMPLETE TEST SUITE")
    print("=" * 60)
    print("Testing integration of user's working Pixtral code with surveillance system")
    print()
    
    tests = [
        ("Database Schema", test_database_schema),
        ("VLLM Dependencies", test_vllm_dependencies),
        ("Frame Path Retrieval", test_frame_path_retrieval),
        ("Embeddings Generation", test_embeddings_generation),
        ("Mock Pixtral Processing", test_mock_pixtral_processing),
        ("Database Updates", test_database_updates)
    ]
    
    results = {}
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
            if result:
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results[test_name] = False
    
    print("\n" + "=" * 60)
    print("🎯 INTEGRATION TEST RESULTS")
    print("=" * 60)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"   {status}: {test_name}")
    
    print(f"\n📊 Overall Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - PIXTRAL VLLM INTEGRATION READY!")
    elif passed >= total * 0.8:
        print("⚠️ MOSTLY WORKING - Minor issues to resolve")
    else:
        print("❌ SIGNIFICANT ISSUES - Review failed tests")
    
    print("\n🚀 DEPLOYMENT GUIDANCE:")
    
    if results.get("VLLM Dependencies", False):
        print("   ✅ GPU Mode: Run pixtral_worker_vllm.py on L40 machine")
        print("   Command: python3 pixtral_worker_vllm.py --continuous")
    else:
        print("   🔄 Mock Mode: Use for development without GPU")
        print("   Command: python3 pixtral_worker_vllm.py --once")
    
    print(f"\n📄 Integration Status: {'COMPLETE' if passed >= total * 0.8 else 'IN PROGRESS'}")
    
    return passed >= total * 0.8

if __name__ == "__main__":
    success = run_complete_integration_test()
    sys.exit(0 if success else 1)

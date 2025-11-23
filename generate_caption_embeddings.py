#!/usr/bin/env python3
"""
Generate Embeddings for Existing Captions
Updates existing captioned frames with embeddings for semantic search
"""

import os
import sys
import json
import logging
from sentence_transformers import SentenceTransformer
from typing import List, Tuple

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from postgres_helper import get_surveillance_db

def generate_embeddings_for_captions():
    """Generate embeddings for all existing captions in the database."""
    
    print("🔢 GENERATING EMBEDDINGS FOR EXISTING CAPTIONS")
    print("=" * 55)
    
    # Initialize embedding model
    print("📚 Loading embedding model...")
    try:
        embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        print("✅ Embedding model loaded successfully")
    except Exception as e:
        print(f"❌ Failed to load embedding model: {e}")
        return False
    
    # Get database connection
    try:
        db = get_surveillance_db()
        print("✅ Database connection established")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False
    
    # Get all frames with captions but no embeddings
    print("\n📊 Checking for frames needing embeddings...")
    
    try:
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Count total captioned frames without embeddings
                cur.execute("""
                    SELECT COUNT(*) 
                    FROM camera_frame_master 
                    WHERE caption IS NOT NULL 
                    AND (caption_embedding IS NULL OR caption_embedding = '')
                """)
                
                total_needing_embeddings = cur.fetchone()[0]
                print(f"📋 Found {total_needing_embeddings} frames needing embeddings")
                
                if total_needing_embeddings == 0:
                    print("✅ All captioned frames already have embeddings!")
                    return True
                
                # Get frames to process
                cur.execute("""
                    SELECT pkid, frame_id, caption
                    FROM camera_frame_master 
                    WHERE caption IS NOT NULL 
                    AND (caption_embedding IS NULL OR caption_embedding = '')
                    ORDER BY pkid
                """)
                
                frames_to_process = cur.fetchall()
                
        print(f"\n🔄 Processing {len(frames_to_process)} frames...")
        
        # Process frames in batches
        batch_size = 10
        total_processed = 0
        total_failed = 0
        
        for i in range(0, len(frames_to_process), batch_size):
            batch = frames_to_process[i:i + batch_size]
            
            print(f"   Batch {i//batch_size + 1}: Processing frames {i+1}-{min(i+batch_size, len(frames_to_process))}")
            
            # Generate embeddings for this batch
            batch_captions = [frame[2] for frame in batch]  # Extract captions
            
            try:
                # Generate embeddings
                batch_embeddings = embedding_model.encode(batch_captions)
                
                # Update database with embeddings
                with db.get_connection() as conn:
                    with conn.cursor() as cur:
                        for j, (pkid, frame_id, caption) in enumerate(batch):
                            try:
                                # Convert embedding to JSON string
                                embedding_json = json.dumps(batch_embeddings[j].tolist())
                                
                                # Update the frame with embedding
                                cur.execute("""
                                    UPDATE camera_frame_master 
                                    SET caption_embedding = %s, updated_at = CURRENT_TIMESTAMP
                                    WHERE pkid = %s
                                """, (embedding_json, pkid))
                                
                                total_processed += 1
                                
                            except Exception as e:
                                print(f"      ❌ Failed to update frame {frame_id}: {e}")
                                total_failed += 1
                
                print(f"      ✅ Batch completed: {len(batch)} embeddings generated")
                
            except Exception as e:
                print(f"      ❌ Batch failed: {e}")
                total_failed += len(batch)
        
        print(f"\n📊 EMBEDDING GENERATION SUMMARY:")
        print(f"   Total processed: {total_processed}")
        print(f"   Total failed: {total_failed}")
        print(f"   Success rate: {(total_processed/(total_processed+total_failed)*100):.1f}%" if (total_processed+total_failed) > 0 else "0.0%")
        
        # Verify results
        print(f"\n🔍 Verifying results...")
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        COUNT(*) as total_frames,
                        COUNT(CASE WHEN caption IS NOT NULL THEN 1 END) as captioned_frames,
                        COUNT(CASE WHEN caption_embedding IS NOT NULL AND caption_embedding != '' THEN 1 END) as frames_with_embeddings
                    FROM camera_frame_master
                """)
                
                result = cur.fetchone()
                total, captioned, with_embeddings = result
                
                print(f"   Total frames: {total}")
                print(f"   Captioned frames: {captioned}")
                print(f"   Frames with embeddings: {with_embeddings}")
                
                if with_embeddings == captioned:
                    print("✅ SUCCESS: All captioned frames now have embeddings!")
                else:
                    print(f"⚠️ PARTIAL: {captioned - with_embeddings} frames still missing embeddings")
                
                # Test sample embedding
                cur.execute("""
                    SELECT caption, caption_embedding 
                    FROM camera_frame_master 
                    WHERE caption_embedding IS NOT NULL 
                    LIMIT 1
                """)
                
                sample = cur.fetchone()
                if sample:
                    caption, embedding_json = sample
                    try:
                        embedding = json.loads(embedding_json)
                        print(f"✅ Sample embedding verification:")
                        print(f"   Caption: {caption[:50]}...")
                        print(f"   Embedding dimensions: {len(embedding)}")
                        print(f"   Sample values: {embedding[:3]}...")
                    except Exception as e:
                        print(f"❌ Sample embedding format issue: {e}")
        
        return total_processed > 0
        
    except Exception as e:
        print(f"❌ Error during embedding generation: {e}")
        return False

def main():
    """Main function."""
    success = generate_embeddings_for_captions()
    
    if success:
        print("\n🎉 EMBEDDING GENERATION COMPLETE!")
        print("✅ The semantic search service is now ready to use")
        print("\n🚀 Next steps:")
        print("   1. Start the API server: python3 semantic_search_api.py")
        print("   2. Test with queries: python3 test_semantic_search.py")
        print("   3. Use curl commands for integration")
    else:
        print("\n❌ EMBEDDING GENERATION FAILED!")
        print("💡 Check the error messages above and try again")
        sys.exit(1)

if __name__ == "__main__":
    main()

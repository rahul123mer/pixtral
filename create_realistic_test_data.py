#!/usr/bin/env python3
"""
Create Realistic Test Data for End-to-End Testing
Updates database with realistic surveillance captions for proper testing
"""

import os
import sys
import json
from sentence_transformers import SentenceTransformer

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from postgres_helper import get_surveillance_db

def create_realistic_surveillance_captions():
    """Create realistic surveillance captions for testing."""
    
    print("🎬 CREATING REALISTIC SURVEILLANCE CAPTIONS")
    print("=" * 50)
    
    # Realistic surveillance captions that would match common queries
    realistic_captions = [
        # School/Educational scenarios
        "A young girl wearing a blue dress walking through the school hallway carrying a backpack",
        "Two students in uniform standing near the entrance, one girl in blue dress talking to friend",
        "Female student in light blue dress sitting in classroom reading a book at desk",
        "A woman in blue dress walking down a dimly lit hallway with closed doors",
        "Girl in blue school uniform walking on cracked asphalt surface near basketball court",
        
        # Security/Weapon scenarios  
        "Security guard holding a knife during routine inspection in the corridor",
        "Person with suspicious object that appears to be a weapon near the entrance",
        "Individual carrying what looks like a knife in the parking area",
        "Security personnel with defensive weapon during patrol in hallway",
        "Person with sharp object detected in the main entrance area",
        
        # Vehicle/License plate scenarios
        "Blue SUV parked in parking lot with visible license plate number ABC123",
        "White car with license plate XYZ789 entering through main gate",
        "Vehicle with plate number DEF456 stopped at security checkpoint",
        "Red sedan with clearly visible license plate GHI321 in visitor parking",
        "Black truck with license plate JKL654 loading area near building entrance",
        
        # General surveillance scenarios
        "A man and two girls standing outside building entrance during daytime",
        "Woman in black dress walking towards parked vehicle in parking lot",
        "Two people in conversation near the main entrance of school building",
        "Individual walking alone in corridor during evening hours",
        "Group of people gathered in outdoor area near school facilities",
        
        # Activity-based scenarios
        "Students playing basketball on outdoor court wearing sports uniforms",
        "Person running across the parking lot carrying a bag",
        "Individual sitting alone on bench reading newspaper in waiting area",
        "People walking in opposite directions in main hallway intersection",
        "Person entering building through main door during school hours"
    ]
    
    try:
        # Initialize embedding model
        print("📚 Loading embedding model...")
        embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Get database connection
        db = get_surveillance_db()
        
        print(f"🔄 Updating {len(realistic_captions)} frames with realistic captions...")
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Get frames to update (first N frames)
                cur.execute("""
                    SELECT pkid, frame_id, camera_id
                    FROM camera_frame_master 
                    ORDER BY pkid 
                    LIMIT %s
                """, (len(realistic_captions),))
                
                frames_to_update = cur.fetchall()
                
                updated_count = 0
                for i, (pkid, frame_id, camera_id) in enumerate(frames_to_update):
                    if i < len(realistic_captions):
                        caption = realistic_captions[i]
                        
                        # Generate embedding for this caption
                        embedding = embedding_model.encode([caption])
                        embedding_json = json.dumps(embedding[0].tolist())
                        
                        # Update the frame with realistic caption and embedding
                        cur.execute("""
                            UPDATE camera_frame_master 
                            SET caption = %s, 
                                caption_embedding = %s,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE pkid = %s
                        """, (caption, embedding_json, pkid))
                        
                        updated_count += 1
                        
                        if (i + 1) % 5 == 0:
                            print(f"   ✅ Updated {i + 1}/{len(realistic_captions)} frames...")
                
                print(f"\n✅ Successfully updated {updated_count} frames with realistic captions")
                
                # Verify the updates
                cur.execute("""
                    SELECT COUNT(*) FROM camera_frame_master 
                    WHERE caption LIKE '%blue dress%' OR 
                          caption LIKE '%weapon%' OR 
                          caption LIKE '%license plate%'
                """)
                
                realistic_count = cur.fetchone()[0]
                print(f"📊 Verification: {realistic_count} frames now have realistic captions")
                
        return True
        
    except Exception as e:
        print(f"❌ Error creating realistic captions: {e}")
        return False

def show_sample_captions():
    """Show sample realistic captions from database."""
    try:
        db = get_surveillance_db()
        
        print(f"\n📝 SAMPLE REALISTIC CAPTIONS IN DATABASE:")
        print("=" * 45)
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Get sample captions by category
                categories = [
                    ("Blue dress", "%blue dress%"),
                    ("Weapon/Security", "%weapon%"),
                    ("License plate", "%license plate%"),
                    ("General surveillance", "%hallway%")
                ]
                
                for category, pattern in categories:
                    cur.execute("""
                        SELECT frame_id, caption 
                        FROM camera_frame_master 
                        WHERE caption LIKE %s 
                        LIMIT 2
                    """, (pattern,))
                    
                    results = cur.fetchall()
                    print(f"\n🏷️ {category}:")
                    for frame_id, caption in results:
                        print(f"   📄 {frame_id}: {caption}")
                
        return True
        
    except Exception as e:
        print(f"❌ Error showing samples: {e}")
        return False

def main():
    """Main function."""
    success = create_realistic_surveillance_captions()
    
    if success:
        show_sample_captions()
        print(f"\n🎉 REALISTIC TEST DATA CREATED SUCCESSFULLY!")
        print("✅ Database now ready for end-to-end testing with realistic scenarios")
        print("\n🧪 Ready to test with queries like:")
        print("   • 'find a girl in blue dress'")
        print("   • 'person with weapon'") 
        print("   • 'license plate detection'")
        print("   • 'students in hallway'")
    else:
        print("\n❌ FAILED TO CREATE REALISTIC TEST DATA")
        sys.exit(1)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Enhanced Caption Processor for Rich Pixtral Search
==================================================

This module solves the limitation identified by the user:
- Current: Search only on caption field "Multiple surveillance images..."
- Problem: User query "female with red top" won't match
- Solution: Create enhanced captions with attribute details

Enhanced Caption Example:
Original: "Multiple surveillance images of individuals in an indoor setting."
Enhanced: "Multiple surveillance images of individuals in an indoor setting. 
          Indoor setting with individuals standing against a wall.
          Female with black hair wearing striped shirt with black and white colors and earrings.
          Male with brown hair wearing black shirt.
          Male with brown hair with beard wearing black polo shirt with glasses.
          Objects visible: chair, wall, door, shirt, glasses, earrings.
          The individuals appear to be in a casual setting, possibly an office or a waiting area."

Author: AI Assistant
Date: November 2024
"""

import json
from typing import Dict, List, Any, Optional

class EnhancedCaptionProcessor:
    """Processes Pixtral analysis to create searchable enhanced captions."""
    
    def __init__(self):
        pass
    
    def create_enhanced_caption(self, pixtral_analysis: Dict[str, Any]) -> str:
        """
        Create an enhanced caption from Pixtral analysis that includes all searchable details.
        
        Args:
            pixtral_analysis: User's Pixtral output format
            
        Returns:
            Enhanced caption with all searchable details
        """
        caption_parts = []
        
        # 1. Base caption and scene
        if pixtral_analysis.get('caption'):
            caption_parts.append(pixtral_analysis['caption'])
        
        if pixtral_analysis.get('scene'):
            caption_parts.append(pixtral_analysis['scene'])
        
        # 2. Detailed person descriptions from attributes
        attributes = pixtral_analysis.get('attributes', [])
        for i, person in enumerate(attributes):
            person_desc = self._create_person_description(person, i + 1)
            if person_desc:
                caption_parts.append(person_desc)
        
        # 3. Objects context
        objects = pixtral_analysis.get('objects', [])
        if objects:
            caption_parts.append(f"Objects visible: {', '.join(objects)}")
        
        # 4. Additional notes
        if pixtral_analysis.get('notes'):
            caption_parts.append(pixtral_analysis['notes'])
        
        # 5. Uncertainties (for completeness)
        if pixtral_analysis.get('uncertainties'):
            caption_parts.append(f"Note: {pixtral_analysis['uncertainties']}")
        
        return ' '.join(caption_parts)
    
    def _create_person_description(self, person_attrs: Dict[str, Any], person_num: int) -> str:
        """Create a natural language description of a person from attributes."""
        desc_parts = []
        
        # Gender
        gender = person_attrs.get('gender')
        if gender:
            desc_parts.append(gender.capitalize())
        
        # Physical attributes
        hair_color = person_attrs.get('hair_color')
        if hair_color and hair_color != 'unknown':
            desc_parts.append(f"with {hair_color} hair")
        
        # Facial features
        if person_attrs.get('beard') == 'yes':
            desc_parts.append("with beard")
        
        if person_attrs.get('mask') == 'yes':
            desc_parts.append("wearing mask")
        
        if person_attrs.get('hat') == 'yes':
            desc_parts.append("wearing hat")
        
        if person_attrs.get('eyewear') == 'yes':
            desc_parts.append("wearing eyewear")
        
        # Clothing
        clothing_wear = person_attrs.get('clothing_wear')
        if clothing_wear and clothing_wear != 'unknown':
            desc_parts.append(f"wearing {clothing_wear}")
        
        # Colors
        top_color = person_attrs.get('top_color')
        if top_color and top_color != 'unknown':
            desc_parts.append(f"with {top_color} top")
        
        bottom_color = person_attrs.get('bottom_color')
        if bottom_color and bottom_color != 'unknown':
            desc_parts.append(f"and {bottom_color} bottom")
        
        # Accessories
        accessories = person_attrs.get('accessories')
        if accessories and accessories != 'none' and accessories != 'unknown':
            desc_parts.append(f"with {accessories}")
        
        if desc_parts:
            return f"Person {person_num}: {' '.join(desc_parts)}."
        else:
            return ""
    
    def compare_captions(self, original_caption: str, enhanced_caption: str, 
                        sample_queries: List[str]) -> Dict[str, Any]:
        """Compare how original vs enhanced captions would perform for sample queries."""
        
        comparison = {
            'original_caption': original_caption,
            'enhanced_caption': enhanced_caption,
            'query_comparisons': []
        }
        
        for query in sample_queries:
            # Simple keyword matching simulation
            original_matches = self._count_keyword_matches(query, original_caption)
            enhanced_matches = self._count_keyword_matches(query, enhanced_caption)
            
            comparison['query_comparisons'].append({
                'query': query,
                'original_matches': original_matches,
                'enhanced_matches': enhanced_matches,
                'improvement': enhanced_matches > original_matches
            })
        
        return comparison
    
    def _count_keyword_matches(self, query: str, caption: str) -> int:
        """Simple keyword matching for demonstration."""
        query_words = query.lower().split()
        caption_words = caption.lower().split()
        
        matches = 0
        for word in query_words:
            if word in caption_words:
                matches += 1
        
        return matches

def demonstrate_enhanced_captions():
    """Demonstrate the enhanced caption functionality."""
    
    print("🧪 ENHANCED CAPTION DEMONSTRATION")
    print("=" * 45)
    
    # User's original Pixtral format
    user_pixtral_output = {
        "caption": "Multiple surveillance images of individuals in an indoor setting.",
        "scene": "Indoor setting with individuals standing against a wall.",
        "attributes": [
            {
                "gender": "female",
                "mask": "no",
                "hair_color": "black", 
                "beard": "no",
                "hat": "no",
                "eyewear": "no",
                "clothing_wear": "striped shirt",
                "top_color": "black and white",
                "bottom_color": "unknown",
                "accessories": "earrings"
            },
            {
                "gender": "male",
                "mask": "no",
                "hair_color": "brown",
                "beard": "no", 
                "hat": "no",
                "eyewear": "no",
                "clothing_wear": "black shirt",
                "top_color": "black",
                "bottom_color": "unknown",
                "accessories": "none"
            },
            {
                "gender": "male",
                "mask": "no",
                "hair_color": "brown",
                "beard": "yes",
                "hat": "no",
                "eyewear": "yes", 
                "clothing_wear": "black polo shirt",
                "top_color": "black",
                "bottom_color": "unknown",
                "accessories": "glasses"
            }
        ],
        "objects": [
            "chair", "wall", "door", "shirt", "glasses", "earrings"
        ],
        "notes": "The individuals appear to be in a casual setting, possibly an office or a waiting area.",
        "uncertainties": "Some details such as bottom color and accessories are unknown for some individuals."
    }
    
    processor = EnhancedCaptionProcessor()
    
    # Generate enhanced caption
    original_caption = user_pixtral_output['caption']
    enhanced_caption = processor.create_enhanced_caption(user_pixtral_output)
    
    print("📋 ORIGINAL CAPTION:")
    print("-" * 25)
    print(f'"{original_caption}"')
    print()
    
    print("🚀 ENHANCED CAPTION:")
    print("-" * 25) 
    print(f'"{enhanced_caption}"')
    print()
    
    # Test queries that would fail with original but work with enhanced
    test_queries = [
        "female with black hair",
        "male with glasses", 
        "person with striped shirt",
        "individual with earrings",
        "male with beard",
        "black and white top",
        "person wearing eyewear",
        "female with accessories"
    ]
    
    print("🔍 SEARCH QUERY COMPARISON:")
    print("-" * 35)
    
    comparison = processor.compare_captions(original_caption, enhanced_caption, test_queries)
    
    improvements = 0
    for query_comp in comparison['query_comparisons']:
        query = query_comp['query']
        original = query_comp['original_matches']
        enhanced = query_comp['enhanced_matches']
        improved = query_comp['improvement']
        
        if improved:
            improvements += 1
        
        print(f"Query: \"{query}\"")
        print(f"  Original matches: {original} | Enhanced matches: {enhanced}")
        print(f"  Result: {'✅ IMPROVED' if improved else '➖ Same'}")
        print()
    
    print("📊 SUMMARY:")
    print("-" * 15)
    print(f"Total queries tested: {len(test_queries)}")
    print(f"Queries improved: {improvements}")
    print(f"Improvement rate: {(improvements/len(test_queries)*100):.1f}%")
    print()
    
    print("🎯 THE SOLUTION:")
    print("-" * 20)
    print("✅ Use enhanced captions for embedding generation")
    print("✅ Store original caption + enhanced version")
    print("✅ Search becomes much more specific and accurate")
    print("✅ Queries like 'female with red top' will now work!")

if __name__ == '__main__':
    demonstrate_enhanced_captions()

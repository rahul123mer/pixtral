#!/usr/bin/env python3
"""
CONFIGURE OPTIMAL PIXTRAL BATCHING
===================================

This script helps you configure the optimal batch_size for your Pixtral processing
based on your expected frame volumes and processing requirements.

Usage:
    python3 configure_optimal_batching.py --profile high_volume
    python3 configure_optimal_batching.py --profile balanced  
    python3 configure_optimal_batching.py --profile real_time

Author: AI Assistant
Date: November 2025
"""

import os
import sys
import yaml
import argparse
from pathlib import Path

class PixtralBatchingOptimizer:
    """Optimize Pixtral batching configuration."""
    
    def __init__(self):
        self.config_file = "config.yaml"
        self.config = self.load_config()
        
    def load_config(self):
        """Load current configuration."""
        try:
            with open(self.config_file, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            return None
    
    def save_config(self, new_config):
        """Save updated configuration."""
        try:
            with open(self.config_file, 'w') as f:
                yaml.dump(new_config, f, default_flow_style=False, indent=2)
            print(f"✅ Configuration saved to {self.config_file}")
        except Exception as e:
            print(f"❌ Error saving config: {e}")
    
    def show_current_config(self):
        """Show current Pixtral configuration."""
        print("📋 CURRENT PIXTRAL CONFIGURATION")
        print("=" * 40)
        
        if self.config:
            pixtral_config = self.config.get('pixtral', {})
            print(f"   batch_size: {pixtral_config.get('batch_size', 'Not set')}")
            print(f"   process_interval: {pixtral_config.get('process_interval', 'Not set')} seconds")
            print(f"   use_vllm: {pixtral_config.get('use_vllm', 'Not set')}")
        else:
            print("   ❌ Could not load configuration")
        print()
    
    def recommend_profile(self, profile):
        """Recommend configuration based on profile."""
        profiles = {
            'real_time': {
                'batch_size': 1,
                'process_interval': 30,
                'description': 'Process each frame immediately for real-time analysis',
                'use_case': 'Security monitoring, immediate alerts',
                'pros': ['Immediate processing', 'Real-time alerts', 'Low latency'],
                'cons': ['Lower throughput', 'Higher API usage', 'More frequent processing'],
                'example': 'Process 1 frame every 30 seconds per camera'
            },
            'balanced': {
                'batch_size': 5,
                'process_interval': 60,
                'description': 'Balance between throughput and responsiveness',
                'use_case': 'General surveillance with moderate frame volumes',
                'pros': ['Good throughput', 'Reasonable latency', 'Balanced resource usage'],
                'cons': ['Some delay for large batches', 'Medium complexity'],
                'example': 'Process 5 frames every 60 seconds per camera'
            },
            'high_volume': {
                'batch_size': 15,
                'process_interval': 60,
                'description': 'Maximum throughput for high-volume processing',
                'use_case': 'Bulk processing, historical analysis',
                'pros': ['Maximum throughput', 'Optimal Pixtral utilization', 'Cost efficient'],
                'cons': ['Higher latency', 'Larger batches take longer'],
                'example': 'Process 15 frames every 60 seconds per camera'
            },
            'conservative': {
                'batch_size': 10,
                'process_interval': 90,
                'description': 'Conservative processing for stable systems',
                'use_case': 'Production systems with reliability focus',
                'pros': ['Stable processing', 'Lower resource usage', 'Predictable timing'],
                'cons': ['Slower processing', 'Higher latency for large volumes'],
                'example': 'Process 10 frames every 90 seconds per camera'
            }
        }
        
        if profile not in profiles:
            print(f"❌ Unknown profile: {profile}")
            print(f"Available profiles: {list(profiles.keys())}")
            return None
            
        return profiles[profile]
    
    def show_profile_details(self, profile_name, profile_config):
        """Show detailed profile information."""
        print(f"📊 PROFILE: {profile_name.upper()}")
        print("=" * 50)
        print(f"Description: {profile_config['description']}")
        print(f"Use case: {profile_config['use_case']}")
        print()
        
        print(f"📦 Configuration:")
        print(f"   batch_size: {profile_config['batch_size']}")
        print(f"   process_interval: {profile_config['process_interval']} seconds")
        print()
        
        print(f"✅ Pros:")
        for pro in profile_config['pros']:
            print(f"   • {pro}")
        print()
        
        print(f"⚠️  Considerations:")
        for con in profile_config['cons']:
            print(f"   • {con}")
        print()
        
        print(f"🎬 Example: {profile_config['example']}")
        print()
    
    def simulate_processing_time(self, profile_config, frame_counts):
        """Simulate processing time for different frame counts."""
        batch_size = profile_config['batch_size']
        process_interval = profile_config['process_interval']
        
        print(f"⏱️  PROCESSING TIME SIMULATION")
        print("-" * 40)
        print(f"Configuration: batch_size={batch_size}, interval={process_interval}s")
        print()
        
        for frames in frame_counts:
            cycles = (frames + batch_size - 1) // batch_size  # Ceiling division
            total_time = cycles * process_interval
            
            print(f"📊 {frames} frames:")
            print(f"   Cycles needed: {cycles}")
            print(f"   Total time: {total_time} seconds ({total_time/60:.1f} minutes)")
            print(f"   Frames per cycle: {min(batch_size, frames)}")
            print()
    
    def apply_profile(self, profile_name):
        """Apply a profile configuration."""
        profile_config = self.recommend_profile(profile_name)
        
        if not profile_config or not self.config:
            return False
            
        # Update configuration
        if 'pixtral' not in self.config:
            self.config['pixtral'] = {}
            
        self.config['pixtral']['batch_size'] = profile_config['batch_size']
        self.config['pixtral']['process_interval'] = profile_config['process_interval']
        
        # Save configuration
        self.save_config(self.config)
        
        print(f"✅ Applied '{profile_name}' profile configuration")
        return True
    
    def show_all_profiles(self):
        """Show all available profiles."""
        print("🔧 AVAILABLE PIXTRAL BATCHING PROFILES")
        print("=" * 50)
        
        profiles = ['real_time', 'balanced', 'high_volume', 'conservative']
        
        for profile_name in profiles:
            profile_config = self.recommend_profile(profile_name)
            self.show_profile_details(profile_name, profile_config)
            
            # Show simulation for common scenarios
            frame_counts = [1, 5, 15, 25]
            self.simulate_processing_time(profile_config, frame_counts)
            print("-" * 50)
            print()

def main():
    """Main function with CLI interface."""
    parser = argparse.ArgumentParser(description="Configure optimal Pixtral batching")
    parser.add_argument('--profile', choices=['real_time', 'balanced', 'high_volume', 'conservative'],
                       help='Apply a predefined profile configuration')
    parser.add_argument('--show-all', action='store_true', 
                       help='Show all available profiles')
    parser.add_argument('--current', action='store_true',
                       help='Show current configuration')
    
    args = parser.parse_args()
    
    optimizer = PixtralBatchingOptimizer()
    
    if args.current:
        optimizer.show_current_config()
    elif args.show_all:
        optimizer.show_all_profiles()
    elif args.profile:
        print("🎯 APPLYING PIXTRAL BATCHING PROFILE")
        print("=" * 40)
        
        profile_config = optimizer.recommend_profile(args.profile)
        optimizer.show_profile_details(args.profile, profile_config)
        
        # Show simulation
        frame_counts = [1, 5, 15, 25, 50]
        optimizer.simulate_processing_time(profile_config, frame_counts)
        
        # Confirm application
        confirm = input("Apply this configuration? (y/N): ").strip().lower()
        if confirm == 'y':
            optimizer.apply_profile(args.profile)
        else:
            print("Configuration not applied")
    else:
        print("🔧 Pixtral Batching Configuration Tool")
        print("=" * 40)
        print("Use --help to see available options")
        print()
        print("Quick commands:")
        print("  --current           Show current configuration")
        print("  --show-all          Show all profiles")
        print("  --profile balanced  Apply balanced profile")
        print()
        
        optimizer.show_current_config()

if __name__ == "__main__":
    main()

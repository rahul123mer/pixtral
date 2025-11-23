#!/usr/bin/env python3
"""
🔍 NVIDIA Pixtral Setup Verification Script
Checks if everything is properly configured for real Pixtral mode
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description=""):
    """Run a command and return success status."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def check_gpu():
    """Check NVIDIA GPU and drivers."""
    print("🔍 Checking NVIDIA GPU Setup...")
    
    # Check nvidia-smi
    success, stdout, stderr = run_command("nvidia-smi --query-gpu=name,driver_version --format=csv,noheader")
    if success and stdout.strip():
        print(f"✅ GPU detected: {stdout.strip()}")
        return True
    else:
        print("❌ nvidia-smi failed or no GPU detected")
        return False

def check_cuda():
    """Check CUDA installation."""
    print("🔍 Checking CUDA...")
    
    success, stdout, stderr = run_command("nvcc --version")
    if success:
        version_line = [line for line in stdout.split('\n') if 'release' in line.lower()]
        if version_line:
            print(f"✅ CUDA installed: {version_line[0].strip()}")
            return True
    
    print("❌ CUDA not found or nvcc not available")
    return False

def check_pytorch_cuda():
    """Check PyTorch CUDA support."""
    print("🔍 Checking PyTorch CUDA support...")
    
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            gpu_count = torch.cuda.device_count()
            print(f"✅ PyTorch CUDA available: {gpu_count} GPU(s)")
            print(f"   Primary GPU: {gpu_name}")
            return True
        else:
            print("❌ PyTorch CUDA not available")
            return False
    except ImportError:
        print("❌ PyTorch not installed")
        return False

def check_vllm():
    """Check VLLM installation."""
    print("🔍 Checking VLLM...")
    
    try:
        import vllm
        print("✅ VLLM imported successfully")
        return True
    except ImportError as e:
        print(f"❌ VLLM import failed: {e}")
        return False

def check_database():
    """Check PostgreSQL connection."""
    print("🔍 Checking PostgreSQL connection...")
    
    try:
        import psycopg2
        conn = psycopg2.connect(
            host='localhost',
            user='aibox_user',
            password='root',
            database='surveillance'
        )
        
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM camera_frame_master")
            count = cur.fetchone()[0]
        
        conn.close()
        print(f"✅ PostgreSQL connected: {count} master records")
        return True
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return False

def check_config_files():
    """Check required configuration files."""
    print("🔍 Checking configuration files...")
    
    files_to_check = [
        "config.yaml",
        "../../.env",
        "schema_surveillance_postgres_simple.sql",
        "pixtral_worker_real_single_frame.py"
    ]
    
    all_good = True
    for file_path in files_to_check:
        if os.path.exists(file_path):
            print(f"✅ {file_path} found")
        else:
            print(f"❌ {file_path} missing")
            all_good = False
    
    return all_good

def test_pixtral_initialization():
    """Test if Pixtral can initialize in real mode."""
    print("🔍 Testing Pixtral VLLM initialization...")
    print("   (This may take a few minutes on first run)")
    
    test_code = '''
import sys
sys.path.append(".")
try:
    from vllm import LLM
    print("🤖 Attempting VLLM model load...")
    llm = LLM(model="mistralai/Pixtral-12B-2409", tokenizer_mode="mistral", max_model_len=4096)
    print("✅ VLLM Pixtral model loaded successfully!")
    print("🎯 Real Pixtral mode is ready!")
except Exception as e:
    print(f"❌ VLLM initialization failed: {e}")
    print("🔄 System will fall back to mock mode")
'''
    
    success, stdout, stderr = run_command(f'python3 -c "{test_code}"')
    if "Real Pixtral mode is ready!" in stdout:
        print("✅ Real Pixtral mode verification successful")
        return True
    else:
        print("❌ Real Pixtral mode verification failed")
        if stderr:
            print(f"   Error: {stderr}")
        return False

def main():
    """Main verification function."""
    print("🚀 NVIDIA PIXTRAL SETUP VERIFICATION")
    print("====================================")
    print("")
    
    checks = [
        ("GPU & Drivers", check_gpu),
        ("CUDA Installation", check_cuda),
        ("PyTorch CUDA", check_pytorch_cuda),
        ("VLLM Installation", check_vllm),
        ("PostgreSQL Database", check_database),
        ("Configuration Files", check_config_files),
        ("Pixtral Real Mode", test_pixtral_initialization)
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\n{'='*50}")
        result = check_func()
        results.append((name, result))
        print("")
    
    # Summary
    print("🎯 VERIFICATION SUMMARY")
    print("======================")
    
    all_passed = True
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} {name}")
        if not passed:
            all_passed = False
    
    print("")
    if all_passed:
        print("🎉 ALL CHECKS PASSED!")
        print("✅ Your system is ready for real Pixtral mode")
        print("")
        print("🚀 Ready to start services:")
        print("   Terminal 1: python3 main.py")
        print("   Terminal 2: python3 pixtral_worker_real_single_frame.py --continuous")
        print("   Terminal 3: python3 agent_api_endpoint_optimized.py")
    else:
        print("❌ Some checks failed. Please fix issues before proceeding.")
        print("   See NVIDIA_COMPLETE_DEPLOYMENT_GUIDE.md for troubleshooting")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

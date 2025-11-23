#!/bin/bash
# 🚀 NVIDIA PIXTRAL SURVEILLANCE SETUP SCRIPT
# Automated setup for new NVIDIA machine

set -e  # Exit on error

echo "🚀 NVIDIA PIXTRAL SURVEILLANCE SETUP"
echo "===================================="
echo ""

# Function to check command success
check_success() {
    if [ $? -eq 0 ]; then
        echo "✅ $1"
    else
        echo "❌ $1 FAILED"
        exit 1
    fi
}

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "❌ Please run as regular user (not root)"
    echo "   Use sudo when needed within the script"
    exit 1
fi

# Step 1: System Update
echo "1️⃣ Updating system..."
sudo apt update && sudo apt upgrade -y
check_success "System updated"

# Step 2: Install essential tools
echo "2️⃣ Installing essential tools..."
sudo apt install -y git wget curl build-essential python3-pip python3-venv
check_success "Essential tools installed"

# Step 3: Check GPU
echo "3️⃣ Checking for NVIDIA GPU..."
if lspci | grep -i nvidia > /dev/null; then
    echo "✅ NVIDIA GPU detected:"
    lspci | grep -i nvidia
else
    echo "❌ No NVIDIA GPU detected. This script requires an NVIDIA GPU."
    exit 1
fi

# Step 4: Install NVIDIA drivers
echo "4️⃣ Installing NVIDIA drivers..."
echo "Available drivers:"
ubuntu-drivers devices

echo "Installing recommended NVIDIA driver..."
sudo apt install -y ubuntu-drivers-common
sudo ubuntu-drivers autoinstall
check_success "NVIDIA drivers installed"

# Step 5: Install CUDA
echo "5️⃣ Installing CUDA toolkit..."
wget -q https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-keyring_1.0-1_all.deb
sudo dpkg -i cuda-keyring_1.0-1_all.deb
sudo apt-get update
sudo apt-get install -y cuda
check_success "CUDA toolkit installed"

# Step 6: Install PostgreSQL
echo "6️⃣ Installing PostgreSQL..."
sudo apt install -y postgresql postgresql-contrib postgresql-client-common
sudo systemctl start postgresql
sudo systemctl enable postgresql
check_success "PostgreSQL installed and started"

# Step 7: Create virtual environment and install dependencies
echo "7️⃣ Setting up Python environment..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
check_success "Virtual environment created"

# Install Python packages
echo "Installing Python dependencies..."
pip install psycopg2-binary PyYAML python-dateutil requests python-dotenv
pip install Flask Flask-CORS sentence-transformers numpy scikit-learn
pip install Pillow opencv-python
check_success "Core dependencies installed"

# Install VLLM and PyTorch with CUDA support
echo "Installing VLLM and PyTorch with CUDA..."
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install vllm transformers accelerate sentencepiece
check_success "VLLM and PyTorch installed"

echo ""
echo "🎉 INSTALLATION COMPLETE!"
echo "========================"
echo ""
echo "⚠️  IMPORTANT: REBOOT REQUIRED FOR GPU DRIVERS"
echo ""
echo "Next steps:"
echo "1. sudo reboot"
echo "2. After reboot, verify GPU: nvidia-smi"
echo "3. Setup database and run services as per guide"
echo ""
echo "📋 Manual steps remaining:"
echo "• Create PostgreSQL user and database"
echo "• Load database schema"
echo "• Configure .env file"
echo "• Start surveillance services"
echo ""
echo "See NVIDIA_COMPLETE_DEPLOYMENT_GUIDE.md for detailed steps!"

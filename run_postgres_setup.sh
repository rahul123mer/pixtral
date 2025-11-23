#!/bin/bash
# PostgreSQL Setup Script for Pixtral Surveillance System
# Uses configuration from root .env file

echo "🚀 Pixtral Surveillance PostgreSQL Setup"
echo "========================================"
echo ""
echo "📋 Configuration (from root .env):"
echo "   Host: localhost"
echo "   User: aibox_user" 
echo "   Password: root"
echo "   Database: surveillance"
echo ""

# Navigate to correct directory
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Show options
echo "🎯 Select setup option:"
echo "   1. Full install (install PostgreSQL + setup database)"
echo "   2. Setup only (PostgreSQL already installed)" 
echo "   3. Test connection"
echo "   4. Show status"
echo ""

read -p "Enter choice (1-4): " choice

case $choice in
    1)
        echo "🔨 Running full PostgreSQL installation..."
        echo "Note: This requires sudo privileges"
        sudo python3 setup_database_complete.py --install
        ;;
    2)
        echo "🔧 Setting up database only..."
        sudo python3 setup_database_complete.py --setup-only
        ;;
    3)
        echo "🧪 Testing database connection..."
        python3 setup_database_complete.py --test
        ;;
    4)
        echo "📊 Showing database status..."
        python3 setup_database_complete.py --status
        ;;
    *)
        echo "❌ Invalid choice. Please run again with 1-4."
        exit 1
        ;;
esac

echo ""
echo "✅ Setup completed! Check output above for any errors."
echo ""
echo "📚 Next steps:"
echo "   1. Test connection: python3 setup_database_complete.py --test"
echo "   2. Check database status: python3 db_setup.py --stats"
echo "   3. Start surveillance system: python3 main.py"

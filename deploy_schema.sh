#!/bin/bash

# =====================================================
# SURVEILLANCE DATABASE SCHEMA DEPLOYMENT SCRIPT
# =====================================================
# This script deploys the complete surveillance database schema
# to a PostgreSQL database system
# =====================================================

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
DB_HOST="localhost"
DB_PORT="5432"
DB_NAME="surveillance"
DB_USER="aibox_user"
SCHEMA_FILE="create_complete_schema.sql"

# Print banner
echo -e "${BLUE}"
echo "======================================================="
echo "   SURVEILLANCE DATABASE SCHEMA DEPLOYMENT"
echo "======================================================="
echo -e "${NC}"

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}📋 $1${NC}"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -h, --host HOST       Database host (default: localhost)"
    echo "  -p, --port PORT       Database port (default: 5432)"
    echo "  -d, --database NAME   Database name (default: surveillance)"
    echo "  -u, --user USER       Database user (default: aibox_user)"
    echo "  -f, --file FILE       Schema file (default: create_complete_schema.sql)"
    echo "  --help                Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                                    # Use all defaults"
    echo "  $0 -h myserver -d mydb -u myuser     # Custom connection"
    echo "  $0 --host prod.db.com --port 5433    # Production server"
    echo ""
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--host)
            DB_HOST="$2"
            shift 2
            ;;
        -p|--port)
            DB_PORT="$2"
            shift 2
            ;;
        -d|--database)
            DB_NAME="$2"
            shift 2
            ;;
        -u|--user)
            DB_USER="$2"
            shift 2
            ;;
        -f|--file)
            SCHEMA_FILE="$2"
            shift 2
            ;;
        --help)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validate inputs
print_info "Validating deployment parameters..."

if [[ ! -f "$SCHEMA_FILE" ]]; then
    print_error "Schema file not found: $SCHEMA_FILE"
    print_info "Make sure you're running this script from the directory containing the schema file"
    exit 1
fi

# Check if psql is available
if ! command -v psql &> /dev/null; then
    print_error "psql command not found"
    print_info "Please install PostgreSQL client tools"
    exit 1
fi

print_status "All prerequisites satisfied"

# Display configuration
echo ""
print_info "Deployment Configuration:"
echo "  📍 Host: $DB_HOST"
echo "  🔌 Port: $DB_PORT"
echo "  🗄️ Database: $DB_NAME" 
echo "  👤 User: $DB_USER"
echo "  📄 Schema File: $SCHEMA_FILE"
echo ""

# Ask for confirmation
read -p "🤔 Proceed with schema deployment? (y/N): " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_warning "Deployment cancelled by user"
    exit 0
fi

# Test database connection
print_info "Testing database connection..."

if ! PGPASSWORD="${PGPASSWORD}" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "SELECT version();" > /dev/null 2>&1; then
    print_error "Cannot connect to database"
    print_info "Please check:"
    echo "  • Database server is running"
    echo "  • Connection parameters are correct"
    echo "  • User has proper permissions"
    echo "  • PGPASSWORD environment variable is set (if needed)"
    echo ""
    echo "Example:"
    echo "  export PGPASSWORD='your_password'"
    echo "  $0"
    exit 1
fi

print_status "Database connection successful"

# Create backup of existing schema (if any)
print_info "Creating backup of existing schema..."

BACKUP_FILE="schema_backup_$(date +%Y%m%d_%H%M%S).sql"

if PGPASSWORD="${PGPASSWORD}" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" --schema-only > "$BACKUP_FILE" 2>/dev/null; then
    print_status "Schema backup created: $BACKUP_FILE"
else
    print_warning "Could not create schema backup (this is normal for empty databases)"
fi

# Deploy the schema
print_info "Deploying surveillance database schema..."

if PGPASSWORD="${PGPASSWORD}" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$SCHEMA_FILE"; then
    print_status "Schema deployment completed successfully!"
else
    print_error "Schema deployment failed"
    exit 1
fi

# Verify deployment
print_info "Verifying schema deployment..."

VERIFICATION_QUERY="
SELECT 
    COUNT(CASE WHEN table_name IN ('camera_frame_master', 'faces', 'lpr', 'weapons', 'objects', 'processing_status', 'search_sessions', 'session_results') THEN 1 END) as tables_created,
    (SELECT COUNT(*) FROM pg_indexes WHERE schemaname = 'public') as indexes_created,
    (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY' AND table_schema = 'public') as foreign_keys_created
FROM information_schema.tables 
WHERE table_schema = 'public';
"

RESULT=$(PGPASSWORD="${PGPASSWORD}" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "$VERIFICATION_QUERY" | tr -d ' ')

if [[ $RESULT =~ ^8\|[0-9]+\|[0-9]+$ ]]; then
    print_status "Schema verification passed!"
    
    # Extract counts
    TABLES=$(echo "$RESULT" | cut -d'|' -f1)
    INDEXES=$(echo "$RESULT" | cut -d'|' -f2) 
    FOREIGN_KEYS=$(echo "$RESULT" | cut -d'|' -f3)
    
    echo ""
    print_info "Deployment Summary:"
    echo "  📊 Tables: $TABLES/8"
    echo "  🚀 Indexes: $INDEXES"
    echo "  🔗 Foreign Keys: $FOREIGN_KEYS"
else
    print_error "Schema verification failed"
    print_info "Some tables may not have been created correctly"
    exit 1
fi

# Final success message
echo ""
echo -e "${GREEN}"
echo "🎉 DEPLOYMENT SUCCESSFUL!"
echo "========================="
echo -e "${NC}"
print_status "Surveillance database schema is ready for:"
echo "  📥 JSON ingestion with Azure upload"
echo "  🎨 Enhanced Pixtral caption processing"  
echo "  🔍 Semantic search with embeddings"
echo "  📋 Session-based progressive filtering"
echo "  🤖 Agent Sam API integration"
echo "  🚀 Production deployment"
echo ""
print_info "Next steps:"
echo "  1. Configure your application's database connection"
echo "  2. Start the JSON ingestion service (main.py)"
echo "  3. Start the Pixtral worker (pixtral_worker_enhanced.py)"
echo "  4. Start the Agent API (agent_api_endpoint_optimized.py)"
echo ""
print_status "Database deployment complete!"

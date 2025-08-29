#!/bin/bash

# Verification script for PostgreSQL configuration update
# This script checks if all configuration files have been properly updated

echo "🔍 Verifying PostgreSQL configuration update..."
echo "======================================"

# Check .env file
echo "✅ Checking .env file..."
if grep -q "postgresql://postgres:postgres@postgres:5432/postgres" .env; then
    echo "   ✓ .env file updated correctly"
else
    echo "   ❌ .env file not updated"
fi

# Check docker-compose.yml
echo "✅ Checking docker-compose.yml..."
if grep -q "POSTGRES_USER=postgres" docker-compose.yml && \
   grep -q "POSTGRES_PASSWORD=postgres" docker-compose.yml && \
   grep -q "POSTGRES_DB=postgres" docker-compose.yml; then
    echo "   ✓ docker-compose.yml updated correctly"  
else
    echo "   ❌ docker-compose.yml not updated"
fi

# Check docker-compose.override.yml
echo "✅ Checking docker-compose.override.yml..."
if grep -q "postgresql://postgres:postgres@postgres:5432/postgres" docker-compose.override.yml; then
    echo "   ✓ docker-compose.override.yml updated correctly"
else
    echo "   ❌ docker-compose.override.yml not updated"
fi

# Check docker-compose.dev.yml
echo "✅ Checking docker-compose.dev.yml..."
if grep -q "POSTGRES_USER=postgres" docker-compose.dev.yml && \
   grep -q "POSTGRES_PASSWORD=postgres" docker-compose.dev.yml && \
   grep -q "POSTGRES_DB=postgres" docker-compose.dev.yml; then
    echo "   ✓ docker-compose.dev.yml updated correctly"
else
    echo "   ❌ docker-compose.dev.yml not updated"
fi

# Check .env.example
echo "✅ Checking .env.example..."
if grep -q "postgresql://postgres:postgres@postgres:5432/postgres" .env.example; then
    echo "   ✓ .env.example updated correctly"
else
    echo "   ❌ .env.example not updated"
fi

# Check README.md
echo "✅ Checking README.md..."
if grep -q "Database.*postgres" README.md && \
   grep -q "User.*postgres" README.md && \
   grep -q "Password.*postgres" README.md; then
    echo "   ✓ README.md updated correctly"
else
    echo "   ❌ README.md not updated"
fi

echo ""
echo "🎉 Configuration update verification complete!"
echo ""
echo "📝 Next steps:"
echo "1. Run 'docker-compose down -v' to remove old volumes"
echo "2. Run 'docker-compose up --build' to start with new configuration"
echo "3. Test database connectivity: 'docker-compose exec postgres psql -U postgres -d postgres'"

#!/bin/bash

# Railway Deployment Script for MS Companion
echo "🚀 Starting MS Companion deployment..."

# Install dependencies
echo "📦 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run database migrations
echo "🗄️ Running database migrations..."
python manage.py migrate

# Collect static files
echo "📁 Collecting static files..."
python manage.py collectstatic --noinput

# Load knowledge base (if not already loaded)
echo "🧠 Loading knowledge base..."
python manage.py ingest_knowledge || echo "⚠️ Knowledge base already loaded or failed to load"

# Verify deployment
echo "🔍 Verifying deployment..."
python verify_deployment.py

echo "✅ Deployment complete!"
echo "🚀 Starting application..."

# Start the application
exec daphne -b 0.0.0.0 -p $PORT ms_companion.asgi:application

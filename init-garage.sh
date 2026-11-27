#!/bin/bash
echo "⏳ Waiting for Garage to be ready..."
sleep 3

echo "📦 Creating 'images' bucket..."
docker compose exec garage /garage bucket create images

echo "🔑 Creating API Key..."
docker compose exec garage /garage key create app-key

echo "🔓 Granting read/write/owner permissions to the key..."
docker compose exec garage /garage bucket allow --read --write --owner images --key app-key

echo "✅ Initialization complete!"
echo "⚠️  IMPORTANT: Copy the 'Key ID' (starts with GK) and 'Secret key' printed above into your main.py file."
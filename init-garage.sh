#!/bin/bash
echo "Waiting for Garage to be ready..."
sleep 3

echo "Creating 'images' bucket..."
docker compose exec garage garage bucket create images

echo "Allowing 'images' bucket in default zone..."
docker compose exec garage garage bucket allow images --zone default

echo "Generating API Key for the 'images' bucket..."
docker compose exec garage garage key new app-key --permission rw --bucket images

echo "Initialization complete!"
echo "IMPORTANT: Copy the 'S3_ACCESS_KEY' and 'S3_SECRET_KEY' printed above into your main.py file."
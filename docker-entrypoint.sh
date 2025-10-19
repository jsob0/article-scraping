#!/bin/bash

# Loop until PostgresSQL is accessible on port 5432
while ! nc -z db 5432; do
  sleep 1
done

echo "PostgresSQL is up - running migrations..."
python manage.py migrate

echo "Running the article scraping process..."
python manage.py scrape_articles

echo "Loading fixture.json"
python manage.py loaddata fixture.json

echo "Starting Django Server..."
exec "$@"

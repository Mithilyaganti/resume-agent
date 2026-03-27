#!/bin/bash
set -e

echo "=== Resume Agent Setup ==="

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Install Playwright browsers
echo "Installing Playwright Chromium..."
playwright install chromium

# Generate sample resume
echo "Generating sample resume..."
python3 src/resume_builder.py

# Copy .env.example if .env doesn't exist
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "Created .env from .env.example — fill in your API keys!"
fi

echo ""
echo "=== Setup Complete ==="
echo "Next steps:"
echo "  1. Edit .env with your GEMINI_API_KEY and SMTP credentials"
echo "  2. Activate venv: source venv/bin/activate"
echo "  3. Run: python -m src.main --help"

#!/bin/bash

echo "🔧 Setting up Python environment for SchemaSense AI..."

# Check if Python is installed
if ! command -v python &> /dev/null && ! command -v python3 &> /dev/null; then
    echo "❌ Python is not installed. Please install Python to proceed."
    exit 1
fi

# Check if pip is installed
if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null; then
    echo "❌ pip is not installed. Please install pip to proceed."
    exit 1
fi

# Step 3: Upgrade pip
echo "⬆️ Upgrading pip..."
python -m pip install --upgrade pip

# Step 4: Install dependencies
echo "📦 Installing packages from requirements.txt..."
pip install -r requirements.txt

# Step 5: Configure environment variables
if [ -f .env ]; then
    echo "⚙️  .env file already exists."
else
    if [ -f .env.example ]; then
        echo "⚙️  Creating .env from .env.example..."
        cp .env.example .env
        echo "⚠️  Please update your .env file with actual credentials!"
    else
        echo "❌ .env and .env.example not found."
    end
fi

# Step 6: Done
echo "✅ Setup complete."

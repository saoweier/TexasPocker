#!/bin/bash
set -e

cd /c/Users/18057/Desktop/cc/Genshin_poker

# Initialize git if needed
if [ ! -d .git ]; then
    git init
fi

# Set remote
git remote set-url origin https://github.com/saoweier/TexasPocker.git 2>/dev/null || git remote add origin https://github.com/saoweier/TexasPocker.git

# Add all files
git add -A

# Commit
git commit -m "Initial commit: Genshin Poker project"

# Push to master
git push -u origin master

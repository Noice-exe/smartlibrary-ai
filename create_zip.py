#!/usr/bin/env python3
import os
import zipfile
import time
from datetime import datetime

def create_project_zip():
    # Files and folders to exclude
    exclude_files = {
        '.replit', 'replit.nix', '.upmconfig.toml', 'uv.lock',
        'library.db', 'create_zip.py', '.git', 'smartlibrary-ai.zip'
    }
    exclude_extensions = {'.pyc', '.pyo', '.db'}
    exclude_folders = {'__pycache__', '.git', 'node_modules', '.cache', '.pythonlibs'}
    
    zip_filename = 'smartlibrary-ai.zip'
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk('.'):
            # Remove excluded directories from the list
            dirs[:] = [d for d in dirs if d not in exclude_folders]
            
            for file in files:
                file_path = os.path.join(root, file)
                
                # Skip excluded files and extensions
                if (file in exclude_files or 
                    any(file.endswith(ext) for ext in exclude_extensions) or
                    file.startswith('.')):
                    continue
                
                try:
                    # Create ZipInfo object with current timestamp
                    arcname = os.path.relpath(file_path, '.')
                    zinfo = zipfile.ZipInfo(arcname)
                    zinfo.date_time = time.localtime(time.time())[:6]
                    
                    # Read file content and add to zip
                    with open(file_path, 'rb') as src:
                        zipf.writestr(zinfo, src.read())
                    print(f"Added: {arcname}")
                except Exception as e:
                    print(f"Skipped {file_path}: {e}")
    
    print(f"\nZIP file created: {zip_filename}")
    print(f"File size: {os.path.getsize(zip_filename) / 1024:.1f} KB")

if __name__ == "__main__":
    create_project_zip()
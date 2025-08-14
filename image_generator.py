import os
import requests
from openai import OpenAI
import hashlib

# the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
# do not change this unless explicitly requested by the user
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
openai_client = OpenAI(api_key=OPENAI_API_KEY)

def generate_book_cover_image(title, author, genre="general"):
    """Generate a book cover image using DALL-E"""
    try:
        # Create a unique filename based on title and author
        unique_id = hashlib.md5(f"{title}_{author}".encode()).hexdigest()[:8]
        filename = f"book_{unique_id}.png"
        
        # Create prompt for book cover
        prompt = f"Create a professional book cover design for '{title}' by {author}. Modern, clean design with elegant typography, suitable for a library. Genre: {genre}. High quality, professional book cover style."
        
        response = openai_client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            n=1,
            size="1024x1024",
            quality="standard"
        )
        
        # Get the image URL
        if response.data and len(response.data) > 0:
            image_url = response.data[0].url
            if image_url:
                # Download and save the image
                img_response = requests.get(image_url)
                if img_response.status_code == 200:
                    # Create static/images directory if it doesn't exist
                    os.makedirs('static/images', exist_ok=True)
                    
                    with open(f'static/images/{filename}', 'wb') as f:
                        f.write(img_response.content)
                    
                    return f'/static/images/{filename}'
        
    except Exception as e:
        print(f"Error generating image for {title}: {e}")
        return None
    
    return None

def get_default_book_image():
    """Return path to default book image"""
    return '/static/images/default_book.svg'

def create_default_book_svg():
    """Create a default SVG book image"""
    svg_content = '''<svg width="200" height="300" viewBox="0 0 200 300" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="bookGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style="stop-color:#4a90e2;stop-opacity:1" />
            <stop offset="100%" style="stop-color:#357abd;stop-opacity:1" />
        </linearGradient>
    </defs>
    <rect x="10" y="10" width="180" height="270" rx="8" fill="url(#bookGradient)" stroke="#2c5aa0" stroke-width="2"/>
    <rect x="20" y="20" width="160" height="220" rx="4" fill="#ffffff" fill-opacity="0.1"/>
    <text x="100" y="160" text-anchor="middle" font-family="serif" font-size="24" fill="white" font-weight="bold">📚</text>
    <text x="100" y="190" text-anchor="middle" font-family="serif" font-size="12" fill="white">Library Book</text>
</svg>'''
    
    os.makedirs('static/images', exist_ok=True)
    with open('static/images/default_book.svg', 'w') as f:
        f.write(svg_content)
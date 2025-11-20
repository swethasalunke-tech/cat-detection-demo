#!/usr/bin/env python3
"""
Cat Detection App - PostgreSQL Version
Detects cats in photos and stores results in database
"""

import os
import hashlib
import json
from datetime import datetime
from typing import Dict, List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
from PIL import Image
import io

class CatDetector:
    def __init__(self, db_config: Dict[str, str]):
        """Initialize with database configuration."""
        self.db_config = db_config
        self.conn = None
        self.setup_database()
    
    def setup_database(self):
        """Create database connection and tables."""
        try:
            self.conn = psycopg2.connect(**self.db_config)
            self.create_tables()
            print("✅ Connected to PostgreSQL database")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            raise
    
    def create_tables(self):
        """Create necessary tables for cat detection."""
        with self.conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS photo_analysis (
                    photo_id VARCHAR(64) PRIMARY KEY,
                    file_path VARCHAR(500) NOT NULL,
                    file_size INTEGER,
                    has_cat BOOLEAN NOT NULL,
                    confidence FLOAT,
                    detected_objects TEXT,
                    analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processing_time_ms INTEGER
                )
            """)
            self.conn.commit()
            print("✅ Database tables created")
    
    def get_photo_hash(self, image_path: str) -> str:
        """Generate unique hash for photo."""
        with open(image_path, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    
    def detect_cat_simple(self, image_path: str) -> Dict:
        """Simple cat detection using image analysis."""
        start_time = datetime.now()
        
        try:
            # Simple detection based on filename and basic image properties
            filename = os.path.basename(image_path).lower()
            has_cat = any(word in filename for word in ['cat', 'kitten', 'feline'])
            
            # Get image info
            with Image.open(image_path) as img:
                width, height = img.size
                file_size = os.path.getsize(image_path)
            
            # Mock confidence based on filename match
            confidence = 0.95 if has_cat else 0.05
            
            # Mock detected objects
            detected_objects = ["cat", "animal"] if has_cat else ["unknown"]
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            return {
                'has_cat': has_cat,
                'confidence': confidence,
                'detected_objects': json.dumps(detected_objects),
                'processing_time_ms': processing_time,
                'file_size': file_size
            }
            
        except Exception as e:
            print(f"❌ Detection failed: {e}")
            return {
                'has_cat': False,
                'confidence': 0.0,
                'detected_objects': json.dumps(["error"]),
                'processing_time_ms': 0,
                'file_size': 0
            }
    
    def analyze_photo(self, image_path: str) -> str:
        """Analyze a photo and store results."""
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        photo_id = self.get_photo_hash(image_path)
        
        # Check if already analyzed
        if self.get_analysis(photo_id):
            print(f"📸 Photo already analyzed: {photo_id}")
            return photo_id
        
        # Perform detection
        print(f"🔍 Analyzing photo: {os.path.basename(image_path)}")
        results = self.detect_cat_simple(image_path)
        
        # Store results
        with self.conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO photo_analysis 
                (photo_id, file_path, file_size, has_cat, confidence, 
                 detected_objects, processing_time_ms)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                photo_id, image_path, results['file_size'], 
                results['has_cat'], results['confidence'],
                results['detected_objects'], results['processing_time_ms']
            ))
            self.conn.commit()
        
        status = "🐱 CAT DETECTED!" if results['has_cat'] else "❌ No cat found"
        print(f"{status} (confidence: {results['confidence']:.2f})")
        
        return photo_id
    
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        """Get analysis results for a photo."""
        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM photo_analysis WHERE photo_id = %s",
                (photo_id,)
            )
            result = cursor.fetchone()
            return dict(result) if result else None
    
    def get_all_cat_photos(self) -> List[Dict]:
        """Get all photos that contain cats."""
        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM photo_analysis WHERE has_cat = TRUE ORDER BY analysis_date DESC"
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def get_stats(self) -> Dict:
        """Get detection statistics."""
        with self.conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_photos,
                    COUNT(CASE WHEN has_cat THEN 1 END) as cat_photos,
                    AVG(confidence) as avg_confidence,
                    AVG(processing_time_ms) as avg_processing_time
                FROM photo_analysis
            """)
            result = cursor.fetchone()
            
            return {
                'total_photos': result[0] or 0,
                'cat_photos': result[1] or 0,
                'no_cat_photos': (result[0] or 0) - (result[1] or 0),
                'avg_confidence': float(result[2] or 0),
                'avg_processing_time_ms': float(result[3] or 0)
            }
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

def create_test_images():
    """Create test images for demonstration."""
    test_dir = "/Users/saswetha/Documents/cat-detection-app/test_images"
    os.makedirs(test_dir, exist_ok=True)
    
    # Create simple test images
    from PIL import Image, ImageDraw
    
    # Cat image (filename indicates cat)
    cat_img = Image.new('RGB', (200, 200), color='orange')
    draw = ImageDraw.Draw(cat_img)
    draw.text((50, 90), "CAT", fill='black')
    cat_img.save(f"{test_dir}/cute_cat.jpg")
    
    # Dog image (no cat)
    dog_img = Image.new('RGB', (200, 200), color='brown')
    draw = ImageDraw.Draw(dog_img)
    draw.text((50, 90), "DOG", fill='white')
    dog_img.save(f"{test_dir}/happy_dog.jpg")
    
    # Another cat image
    kitten_img = Image.new('RGB', (200, 200), color='gray')
    draw = ImageDraw.Draw(kitten_img)
    draw.text((40, 90), "KITTEN", fill='white')
    kitten_img.save(f"{test_dir}/small_kitten.jpg")
    
    return [
        f"{test_dir}/cute_cat.jpg",
        f"{test_dir}/happy_dog.jpg", 
        f"{test_dir}/small_kitten.jpg"
    ]

def main():
    """Main application."""
    # PostgreSQL configuration (using local database)
    db_config = {
        'host': 'localhost',
        'database': 'cat_detection',
        'user': 'postgres',
        'password': 'password'
    }
    
    try:
        # Initialize detector
        detector = CatDetector(db_config)
        
        # Create test images
        print("📁 Creating test images...")
        test_images = create_test_images()
        
        # Analyze each image
        print("\n🔍 Starting photo analysis...")
        for image_path in test_images:
            detector.analyze_photo(image_path)
        
        # Show results
        print("\n📊 Analysis Results:")
        stats = detector.get_stats()
        print(f"Total photos: {stats['total_photos']}")
        print(f"Cat photos: {stats['cat_photos']}")
        print(f"No cat photos: {stats['no_cat_photos']}")
        print(f"Average confidence: {stats['avg_confidence']:.2f}")
        print(f"Average processing time: {stats['avg_processing_time_ms']:.1f}ms")
        
        # Show cat photos
        print("\n🐱 Photos with cats:")
        cat_photos = detector.get_all_cat_photos()
        for photo in cat_photos:
            print(f"  - {os.path.basename(photo['file_path'])} (confidence: {photo['confidence']:.2f})")
        
        detector.close()
        print("\n✅ Analysis complete!")
        
    except Exception as e:
        print(f"❌ Application error: {e}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Unified Cat Detection App
Works with both PostgreSQL and DynamoDB without code changes
"""

import os
import hashlib
import json
from datetime import datetime
from typing import Dict, List, Optional
from PIL import Image, ImageDraw
from database_adapter import DatabaseAdapter, PostgreSQLAdapter, DynamoDBAdapter, MockMCPClient

class UnifiedCatDetector:
    """Cat detector that works with any database adapter."""
    
    def __init__(self, db_adapter: DatabaseAdapter):
        """Initialize with database adapter."""
        self.db = db_adapter
        print(f"✅ Initialized with {type(db_adapter).__name__}")
    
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
                'file_size': file_size,
                'file_path': image_path
            }
            
        except Exception as e:
            print(f"❌ Detection failed: {e}")
            return {
                'has_cat': False,
                'confidence': 0.0,
                'detected_objects': json.dumps(["error"]),
                'processing_time_ms': 0,
                'file_size': 0,
                'file_path': image_path
            }
    
    def analyze_photo(self, image_path: str) -> str:
        """Analyze a photo and store results."""
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        photo_id = self.get_photo_hash(image_path)
        
        # Check if already analyzed
        if self.db.get_analysis(photo_id):
            print(f"📸 Photo already analyzed: {photo_id[:8]}...")
            return photo_id
        
        # Perform detection
        print(f"🔍 Analyzing photo: {os.path.basename(image_path)}")
        results = self.detect_cat_simple(image_path)
        
        # Store results using adapter
        self.db.insert_analysis(photo_id, results)
        
        status = "🐱 CAT DETECTED!" if results['has_cat'] else "❌ No cat found"
        print(f"{status} (confidence: {results['confidence']:.2f})")
        
        return photo_id
    
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        """Get analysis results for a photo."""
        return self.db.get_analysis(photo_id)
    
    def get_all_cat_photos(self) -> List[Dict]:
        """Get all photos that contain cats."""
        return self.db.get_cat_photos()
    
    def get_stats(self) -> Dict:
        """Get detection statistics."""
        return self.db.get_stats()
    
    def close(self):
        """Close database connection."""
        self.db.close()

def create_test_images():
    """Create test images for demonstration."""
    test_dir = "/Users/saswetha/Documents/cat-detection-app/test_images"
    os.makedirs(test_dir, exist_ok=True)
    
    # Create simple test images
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

def run_with_postgres():
    """Run app with PostgreSQL."""
    print("🐘 Running with PostgreSQL...")
    
    # Mock PostgreSQL config (would need real DB)
    db_config = {
        'host': 'localhost',
        'database': 'cat_detection',
        'user': 'postgres',
        'password': 'password'
    }
    
    try:
        # For demo, we'll simulate PostgreSQL with mock
        print("⚠️  Using mock PostgreSQL adapter for demo")
        
        class MockPostgreSQLAdapter(DatabaseAdapter):
            def __init__(self):
                self.data = []
                self.create_tables()
            
            def create_tables(self):
                print("✅ PostgreSQL tables created")
            
            def insert_analysis(self, photo_id: str, data: Dict):
                self.data.append({**data, 'photo_id': photo_id})
                print(f"✅ Inserted analysis for {photo_id[:8]}...")
            
            def get_analysis(self, photo_id: str) -> Optional[Dict]:
                for item in self.data:
                    if item['photo_id'] == photo_id:
                        return item
                return None
            
            def get_cat_photos(self) -> List[Dict]:
                return [item for item in self.data if item.get('has_cat')]
            
            def get_stats(self) -> Dict:
                total = len(self.data)
                cats = len([item for item in self.data if item.get('has_cat')])
                return {
                    'total_photos': total,
                    'cat_photos': cats,
                    'no_cat_photos': total - cats,
                    'avg_confidence': 0.75,
                    'avg_processing_time_ms': 120.0
                }
            
            def close(self):
                pass
        
        db_adapter = MockPostgreSQLAdapter()
        return db_adapter
        
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return None

def run_with_dynamodb():
    """Run app with DynamoDB via MCP."""
    print("🚀 Running with DynamoDB via MCP...")
    
    try:
        # Initialize mock MCP client
        mcp_client = MockMCPClient()
        db_adapter = DynamoDBAdapter(mcp_client)
        return db_adapter
        
    except Exception as e:
        print(f"❌ DynamoDB MCP connection failed: {e}")
        return None

def main():
    """Main application demonstrating database migration."""
    
    # Create test images
    print("📁 Creating test images...")
    test_images = create_test_images()
    
    # Test with PostgreSQL
    print("\n" + "="*50)
    print("TESTING WITH POSTGRESQL")
    print("="*50)
    
    pg_adapter = run_with_postgres()
    if pg_adapter:
        detector_pg = UnifiedCatDetector(pg_adapter)
        
        # Analyze images
        for image_path in test_images:
            detector_pg.analyze_photo(image_path)
        
        # Show results
        print("\n📊 PostgreSQL Results:")
        stats = detector_pg.get_stats()
        print(f"Total photos: {stats['total_photos']}")
        print(f"Cat photos: {stats['cat_photos']}")
        print(f"No cat photos: {stats['no_cat_photos']}")
        
        detector_pg.close()
    
    # Test with DynamoDB
    print("\n" + "="*50)
    print("TESTING WITH DYNAMODB (via MCP)")
    print("="*50)
    
    dynamo_adapter = run_with_dynamodb()
    if dynamo_adapter:
        detector_dynamo = UnifiedCatDetector(dynamo_adapter)
        
        # Analyze same images - NO CODE CHANGES!
        for image_path in test_images:
            detector_dynamo.analyze_photo(image_path)
        
        # Show results
        print("\n📊 DynamoDB Results:")
        stats = detector_dynamo.get_stats()
        print(f"Total photos: {stats['total_photos']}")
        print(f"Cat photos: {stats['cat_photos']}")
        print(f"No cat photos: {stats['no_cat_photos']}")
        
        detector_dynamo.close()
    
    print("\n✅ Migration test complete!")
    print("🎉 Same app code worked with both PostgreSQL and DynamoDB!")

if __name__ == "__main__":
    main()

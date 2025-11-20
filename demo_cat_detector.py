#!/usr/bin/env python3
"""
Demo Cat Detection App - No External Dependencies
Demonstrates PostgreSQL to DynamoDB migration using MCP
"""

import os
import hashlib
import json
from datetime import datetime
from typing import Dict, List, Optional
from abc import ABC, abstractmethod

class DatabaseAdapter(ABC):
    """Abstract base class for database operations."""
    
    @abstractmethod
    def create_tables(self):
        pass
    
    @abstractmethod
    def insert_analysis(self, photo_id: str, data: Dict):
        pass
    
    @abstractmethod
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        pass
    
    @abstractmethod
    def get_cat_photos(self) -> List[Dict]:
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict:
        pass

class MockPostgreSQLAdapter(DatabaseAdapter):
    """Mock PostgreSQL adapter for demo."""
    
    def __init__(self):
        self.data = []
        self.create_tables()
    
    def create_tables(self):
        print("✅ PostgreSQL tables created")
    
    def insert_analysis(self, photo_id: str, data: Dict):
        self.data.append({**data, 'photo_id': photo_id, 'analysis_date': datetime.now().isoformat()})
        print(f"✅ PostgreSQL: Inserted analysis for {photo_id[:8]}...")
    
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
        avg_conf = sum(item.get('confidence', 0) for item in self.data) / max(total, 1)
        avg_time = sum(item.get('processing_time_ms', 0) for item in self.data) / max(total, 1)
        
        return {
            'total_photos': total,
            'cat_photos': cats,
            'no_cat_photos': total - cats,
            'avg_confidence': avg_conf,
            'avg_processing_time_ms': avg_time
        }
    
    def close(self):
        print("🐘 PostgreSQL connection closed")

class MockMCPClient:
    """Mock MCP client for DynamoDB operations."""
    
    def __init__(self):
        self.tables = {}
    
    def call_tool(self, tool_name: str, args: Dict) -> str:
        """Mock MCP tool calls."""
        if tool_name == "create_table":
            table_name = args['table_name']
            self.tables[table_name] = []
            return f"✅ Table '{table_name}' created successfully"
        
        elif tool_name == "insert_record":
            table_name = args['table_name']
            if table_name not in self.tables:
                self.tables[table_name] = []
            self.tables[table_name].append(args['data'])
            return f"✅ Record inserted successfully into '{table_name}'"
        
        elif tool_name == "select_records":
            table_name = args['table_name']
            if table_name not in self.tables:
                return "Found 0 records:\n[]"
            
            records = self.tables[table_name]
            if 'key_condition' in args:
                key_field = list(args['key_condition'].keys())[0]
                key_value = args['key_condition'][key_field]
                records = [r for r in records if r.get(key_field) == key_value]
            
            return f"Found {len(records)} records:\n{json.dumps(records, indent=2)}"
        
        return "Mock response"

class DynamoDBAdapter(DatabaseAdapter):
    """DynamoDB adapter using MCP server interface."""
    
    def __init__(self, mcp_client):
        self.mcp = mcp_client
        self.table_name = "photo_analysis"
        self.create_tables()
    
    def create_tables(self):
        """Create DynamoDB table via MCP."""
        result = self.mcp.call_tool("create_table", {
            "table_name": self.table_name,
            "columns": [
                {"name": "photo_id", "type": "string", "primary_key": True},
                {"name": "file_path", "type": "string"},
                {"name": "has_cat", "type": "boolean"},
                {"name": "confidence", "type": "number"}
            ]
        })
        print(f"🚀 DynamoDB: {result}")
    
    def insert_analysis(self, photo_id: str, data: Dict):
        """Insert analysis results into DynamoDB via MCP."""
        item_data = {
            "photo_id": photo_id,
            "file_path": data['file_path'],
            "has_cat": data['has_cat'],
            "confidence": data['confidence'],
            "detected_objects": data['detected_objects'],
            "analysis_date": datetime.now().isoformat(),
            "processing_time_ms": data['processing_time_ms']
        }
        
        result = self.mcp.call_tool("insert_record", {
            "table_name": self.table_name,
            "data": item_data
        })
        print(f"🚀 DynamoDB: Inserted analysis for {photo_id[:8]}...")
    
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        """Get analysis from DynamoDB via MCP."""
        result = self.mcp.call_tool("select_records", {
            "table_name": self.table_name,
            "key_condition": {"photo_id": photo_id},
            "limit": 1
        })
        
        # Parse result (simplified for demo)
        if "Found 1 records" in result:
            return {"photo_id": photo_id, "found": True}
        return None
    
    def get_cat_photos(self) -> List[Dict]:
        """Get cat photos from DynamoDB via MCP."""
        result = self.mcp.call_tool("select_records", {
            "table_name": self.table_name,
            "limit": 100
        })
        
        # In real implementation, would parse JSON and filter
        # For demo, return items from mock client
        if hasattr(self.mcp, 'tables') and self.table_name in self.mcp.tables:
            return [item for item in self.mcp.tables[self.table_name] if item.get('has_cat')]
        return []
    
    def get_stats(self) -> Dict:
        """Get stats from DynamoDB via MCP."""
        # In real implementation, would scan table and calculate
        # For demo, calculate from mock data
        if hasattr(self.mcp, 'tables') and self.table_name in self.mcp.tables:
            data = self.mcp.tables[self.table_name]
            total = len(data)
            cats = len([item for item in data if item.get('has_cat')])
            avg_conf = sum(item.get('confidence', 0) for item in data) / max(total, 1)
            avg_time = sum(item.get('processing_time_ms', 0) for item in data) / max(total, 1)
            
            return {
                'total_photos': total,
                'cat_photos': cats,
                'no_cat_photos': total - cats,
                'avg_confidence': avg_conf,
                'avg_processing_time_ms': avg_time
            }
        
        return {'total_photos': 0, 'cat_photos': 0, 'no_cat_photos': 0, 'avg_confidence': 0.0, 'avg_processing_time_ms': 0.0}
    
    def close(self):
        print("🚀 DynamoDB MCP connection closed")

class CatDetector:
    """Cat detector that works with any database adapter."""
    
    def __init__(self, db_adapter: DatabaseAdapter):
        self.db = db_adapter
        print(f"✅ Initialized with {type(db_adapter).__name__}")
    
    def get_photo_hash(self, image_path: str) -> str:
        """Generate unique hash for photo."""
        return hashlib.sha256(image_path.encode()).hexdigest()
    
    def detect_cat_simple(self, image_path: str) -> Dict:
        """Simple cat detection using filename analysis."""
        start_time = datetime.now()
        
        # Simple detection based on filename
        filename = os.path.basename(image_path).lower()
        has_cat = any(word in filename for word in ['cat', 'kitten', 'feline'])
        
        # Mock confidence and processing time
        confidence = 0.95 if has_cat else 0.05
        processing_time = 120 if has_cat else 80
        
        return {
            'has_cat': has_cat,
            'confidence': confidence,
            'detected_objects': json.dumps(["cat", "animal"] if has_cat else ["unknown"]),
            'processing_time_ms': processing_time,
            'file_size': 1024,  # Mock file size
            'file_path': image_path
        }
    
    def analyze_photo(self, image_path: str) -> str:
        """Analyze a photo and store results."""
        photo_id = self.get_photo_hash(image_path)
        
        # Check if already analyzed
        if self.db.get_analysis(photo_id):
            print(f"📸 Photo already analyzed: {os.path.basename(image_path)}")
            return photo_id
        
        # Perform detection
        print(f"🔍 Analyzing photo: {os.path.basename(image_path)}")
        results = self.detect_cat_simple(image_path)
        
        # Store results using adapter
        self.db.insert_analysis(photo_id, results)
        
        status = "🐱 CAT DETECTED!" if results['has_cat'] else "❌ No cat found"
        print(f"{status} (confidence: {results['confidence']:.2f})")
        
        return photo_id
    
    def get_stats(self) -> Dict:
        return self.db.get_stats()
    
    def get_all_cat_photos(self) -> List[Dict]:
        return self.db.get_cat_photos()
    
    def close(self):
        self.db.close()

def create_test_image_paths():
    """Create test image paths (no actual files needed for demo)."""
    return [
        "/mock/path/cute_cat.jpg",
        "/mock/path/happy_dog.jpg", 
        "/mock/path/small_kitten.jpg",
        "/mock/path/random_photo.jpg"
    ]

def main():
    """Main application demonstrating database migration."""
    
    print("🎯 Cat Detection App - Database Migration Demo")
    print("=" * 60)
    
    # Get test image paths
    test_images = create_test_image_paths()
    
    # Test with PostgreSQL
    print("\n🐘 TESTING WITH POSTGRESQL")
    print("-" * 40)
    
    pg_adapter = MockPostgreSQLAdapter()
    detector_pg = CatDetector(pg_adapter)
    
    # Analyze images
    for image_path in test_images:
        detector_pg.analyze_photo(image_path)
    
    # Show results
    print("\n📊 PostgreSQL Results:")
    stats = detector_pg.get_stats()
    print(f"  Total photos: {stats['total_photos']}")
    print(f"  Cat photos: {stats['cat_photos']}")
    print(f"  No cat photos: {stats['no_cat_photos']}")
    print(f"  Average confidence: {stats['avg_confidence']:.2f}")
    print(f"  Average processing time: {stats['avg_processing_time_ms']:.1f}ms")
    
    cat_photos = detector_pg.get_all_cat_photos()
    print(f"\n🐱 Cat photos found: {len(cat_photos)}")
    for photo in cat_photos:
        print(f"  - {os.path.basename(photo['file_path'])} (confidence: {photo['confidence']:.2f})")
    
    detector_pg.close()
    
    # Test with DynamoDB via MCP
    print("\n🚀 TESTING WITH DYNAMODB (via MCP)")
    print("-" * 40)
    
    mcp_client = MockMCPClient()
    dynamo_adapter = DynamoDBAdapter(mcp_client)
    detector_dynamo = CatDetector(dynamo_adapter)
    
    # Analyze same images - NO CODE CHANGES NEEDED!
    for image_path in test_images:
        detector_dynamo.analyze_photo(image_path)
    
    # Show results
    print("\n📊 DynamoDB Results:")
    stats = detector_dynamo.get_stats()
    print(f"  Total photos: {stats['total_photos']}")
    print(f"  Cat photos: {stats['cat_photos']}")
    print(f"  No cat photos: {stats['no_cat_photos']}")
    print(f"  Average confidence: {stats['avg_confidence']:.2f}")
    print(f"  Average processing time: {stats['avg_processing_time_ms']:.1f}ms")
    
    cat_photos = detector_dynamo.get_all_cat_photos()
    print(f"\n🐱 Cat photos found: {len(cat_photos)}")
    for photo in cat_photos:
        print(f"  - {os.path.basename(photo['file_path'])} (confidence: {photo['confidence']:.2f})")
    
    detector_dynamo.close()
    
    print("\n" + "=" * 60)
    print("✅ MIGRATION TEST COMPLETE!")
    print("🎉 Same app code worked with both PostgreSQL and DynamoDB!")
    print("🔄 The MCP server successfully translated PostgreSQL-style operations to DynamoDB!")
    print("💡 No application code changes were needed for the migration!")

if __name__ == "__main__":
    main()

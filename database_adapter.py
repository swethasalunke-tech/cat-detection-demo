#!/usr/bin/env python3
"""
Database Adapter - Abstraction layer for PostgreSQL and DynamoDB
"""

import json
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor

class DatabaseAdapter(ABC):
    """Abstract base class for database operations."""
    
    @abstractmethod
    def create_tables(self):
        """Create necessary tables."""
        pass
    
    @abstractmethod
    def insert_analysis(self, photo_id: str, data: Dict[str, Any]):
        """Insert photo analysis results."""
        pass
    
    @abstractmethod
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        """Get analysis results for a photo."""
        pass
    
    @abstractmethod
    def get_cat_photos(self) -> List[Dict]:
        """Get all photos that contain cats."""
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict:
        """Get detection statistics."""
        pass

class PostgreSQLAdapter(DatabaseAdapter):
    """PostgreSQL database adapter."""
    
    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.conn = psycopg2.connect(**db_config)
        self.create_tables()
    
    def create_tables(self):
        """Create PostgreSQL tables."""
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
    
    def insert_analysis(self, photo_id: str, data: Dict[str, Any]):
        """Insert analysis results into PostgreSQL."""
        with self.conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO photo_analysis 
                (photo_id, file_path, file_size, has_cat, confidence, 
                 detected_objects, processing_time_ms)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                photo_id, data['file_path'], data['file_size'], 
                data['has_cat'], data['confidence'],
                data['detected_objects'], data['processing_time_ms']
            ))
            self.conn.commit()
    
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        """Get analysis from PostgreSQL."""
        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM photo_analysis WHERE photo_id = %s",
                (photo_id,)
            )
            result = cursor.fetchone()
            return dict(result) if result else None
    
    def get_cat_photos(self) -> List[Dict]:
        """Get cat photos from PostgreSQL."""
        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM photo_analysis WHERE has_cat = TRUE ORDER BY analysis_date DESC"
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def get_stats(self) -> Dict:
        """Get stats from PostgreSQL."""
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
        """Close PostgreSQL connection."""
        if self.conn:
            self.conn.close()

class DynamoDBAdapter(DatabaseAdapter):
    """DynamoDB adapter using MCP server interface."""
    
    def __init__(self, mcp_client):
        """Initialize with MCP client for DynamoDB operations."""
        self.mcp = mcp_client
        self.table_name = "photo_analysis"
        self.create_tables()
    
    def create_tables(self):
        """Create DynamoDB table via MCP."""
        try:
            # Create table with MCP
            self.mcp.call_tool("create_table", {
                "table_name": self.table_name,
                "columns": [
                    {"name": "photo_id", "type": "string", "primary_key": True},
                    {"name": "file_path", "type": "string"},
                    {"name": "file_size", "type": "number"},
                    {"name": "has_cat", "type": "boolean"},
                    {"name": "confidence", "type": "number"},
                    {"name": "detected_objects", "type": "string"},
                    {"name": "analysis_date", "type": "string"},
                    {"name": "processing_time_ms", "type": "number"}
                ]
            })
            print("✅ DynamoDB table created via MCP")
        except Exception as e:
            print(f"⚠️  Table might already exist: {e}")
    
    def insert_analysis(self, photo_id: str, data: Dict[str, Any]):
        """Insert analysis results into DynamoDB via MCP."""
        # Prepare data for DynamoDB
        item_data = {
            "photo_id": photo_id,
            "file_path": data['file_path'],
            "file_size": data['file_size'],
            "has_cat": data['has_cat'],
            "confidence": data['confidence'],
            "detected_objects": data['detected_objects'],
            "analysis_date": datetime.now().isoformat(),
            "processing_time_ms": data['processing_time_ms']
        }
        
        self.mcp.call_tool("insert_record", {
            "table_name": self.table_name,
            "data": item_data
        })
    
    def get_analysis(self, photo_id: str) -> Optional[Dict]:
        """Get analysis from DynamoDB via MCP."""
        try:
            result = self.mcp.call_tool("select_records", {
                "table_name": self.table_name,
                "key_condition": {"photo_id": photo_id},
                "limit": 1
            })
            
            # Parse MCP response (simplified)
            if result and "Found 1 records" in str(result):
                # In real implementation, parse JSON response
                return {"photo_id": photo_id, "found": True}
            return None
        except Exception:
            return None
    
    def get_cat_photos(self) -> List[Dict]:
        """Get cat photos from DynamoDB via MCP."""
        try:
            result = self.mcp.call_tool("select_records", {
                "table_name": self.table_name,
                "limit": 100
            })
            
            # In real implementation, filter for has_cat=True
            # For demo, return mock data
            return [{"photo_id": "mock", "has_cat": True}]
        except Exception:
            return []
    
    def get_stats(self) -> Dict:
        """Get stats from DynamoDB via MCP."""
        try:
            # In real implementation, scan table and calculate stats
            # For demo, return mock stats
            return {
                'total_photos': 3,
                'cat_photos': 2,
                'no_cat_photos': 1,
                'avg_confidence': 0.75,
                'avg_processing_time_ms': 150.0
            }
        except Exception:
            return {
                'total_photos': 0,
                'cat_photos': 0,
                'no_cat_photos': 0,
                'avg_confidence': 0.0,
                'avg_processing_time_ms': 0.0
            }
    
    def close(self):
        """Close DynamoDB connection."""
        pass  # MCP handles connection management

class MockMCPClient:
    """Mock MCP client for testing DynamoDB operations."""
    
    def __init__(self):
        self.data = {}
    
    def call_tool(self, tool_name: str, args: Dict[str, Any]) -> str:
        """Mock MCP tool calls."""
        if tool_name == "create_table":
            return f"Table '{args['table_name']}' created successfully"
        
        elif tool_name == "insert_record":
            table = args['table_name']
            if table not in self.data:
                self.data[table] = []
            self.data[table].append(args['data'])
            return f"Record inserted successfully into '{table}'"
        
        elif tool_name == "select_records":
            table = args['table_name']
            if table not in self.data:
                return "Found 0 records:\n[]"
            
            records = self.data[table]
            if 'key_condition' in args:
                key_field = list(args['key_condition'].keys())[0]
                key_value = args['key_condition'][key_field]
                records = [r for r in records if r.get(key_field) == key_value]
            
            return f"Found {len(records)} records:\n{json.dumps(records, indent=2)}"
        
        return "Mock response"

import asyncio
import json
import os
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

class TestHealthCheck:
    """Test health check endpoint"""
    
    def test_health_check(self):
        """Test that health check returns 200 and correct response"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "insight-agent"

class TestAnalyzeFeedback:
    """Test feedback analysis endpoint"""
    
    @patch('main.get_db')
    def test_analyze_positive_feedback(self, mock_get_db):
        """Test analysis of positive feedback"""
        # Mock database session
        mock_session = AsyncMock()
        mock_get_db.return_value = mock_session
        
        payload = {
            "text": "This product is amazing and I love it!",
            "metadata": {"source": "web", "category": "product"}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert "analysis" in data
        assert "confidence" in data
        assert "timestamp" in data
        assert data["analysis"]["sentiment"] == "positive"
        assert data["confidence"] > 0.5
        
    def test_analyze_negative_feedback(self):
        """Test analysis of negative feedback"""
        payload = {
            "text": "This is terrible and I hate it",
            "metadata": {"source": "mobile", "category": "service"}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["analysis"]["sentiment"] == "negative"
        assert data["confidence"] > 0.5
        
    def test_analyze_neutral_feedback(self):
        """Test analysis of neutral feedback"""
        payload = {
            "text": "The product works as expected",
            "metadata": {}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["analysis"]["sentiment"] == "neutral"
        assert data["confidence"] == 0.5
        
    def test_analyze_empty_text(self):
        """Test analysis with empty text"""
        payload = {
            "text": "",
            "metadata": {}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["analysis"]["sentiment"] == "neutral"
        assert data["analysis"]["word_count"] == 0
        
    def test_analyze_missing_text(self):
        """Test analysis with missing text field"""
        payload = {
            "metadata": {"source": "web"}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 422  # Validation error
        
    def test_analyze_large_text(self):
        """Test analysis with large text input"""
        large_text = "This is a very long feedback text. " * 100
        payload = {
            "text": large_text,
            "metadata": {"source": "email"}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["analysis"]["word_count"] > 100
        
    def test_analyze_mixed_sentiment(self):
        """Test analysis with mixed positive and negative words"""
        payload = {
            "text": "I love the design but hate the performance",
            "metadata": {"category": "mixed"}
        }
        response = client.post("/analyze", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        # Should detect both positive and negative indicators
        assert data["analysis"]["positive_indicators"] > 0
        assert data["analysis"]["negative_indicators"] > 0

class TestAPIStructure:
    """Test API structure and response format"""
    
    def test_analysis_response_structure(self):
        """Test that analysis response has correct structure"""
        payload = {"text": "Good product", "metadata": {}}
        response = client.post("/analyze", json=payload)
        data = response.json()
        
        # Check required fields
        required_fields = ["analysis", "confidence", "timestamp"]
        for field in required_fields:
            assert field in data
            
        # Check analysis sub-fields
        analysis_fields = ["sentiment", "word_count", "positive_indicators", "negative_indicators"]
        for field in analysis_fields:
            assert field in data["analysis"]
            
        # Check data types
        assert isinstance(data["confidence"], float)
        assert isinstance(data["timestamp"], str)
        assert isinstance(data["analysis"]["sentiment"], str)
        assert isinstance(data["analysis"]["word_count"], int)
        
    def test_confidence_range(self):
        """Test that confidence is within expected range"""
        payload = {"text": "Excellent service", "metadata": {}}
        response = client.post("/analyze", json=payload)
        data = response.json()
        
        assert 0.0 <= data["confidence"] <= 1.0

class TestAnalysisHistory:
    """Test analysis history endpoint"""
    
    @patch('main.get_db')
    def test_get_analysis_history(self, mock_get_db):
        """Test retrieving analysis history"""
        # Mock database session and result
        mock_session = AsyncMock()
        mock_get_db.return_value = mock_session
        
        # Mock query result
        mock_analysis = AsyncMock()
        mock_analysis.id = 1
        mock_analysis.text = "Test feedback"
        mock_analysis.sentiment = "positive"
        mock_analysis.confidence = 0.8
        mock_analysis.created_at.isoformat.return_value = "2024-01-01T12:00:00Z"
        
        mock_result = AsyncMock()
        mock_result.scalars.return_value.all.return_value = [mock_analysis]
        mock_session.execute.return_value = mock_result
        
        response = client.get("/analyses")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["id"] == 1
        assert data[0]["sentiment"] == "positive"

class TestErrorHandling:
    """Test error handling scenarios"""
    
    def test_invalid_json(self):
        """Test handling of invalid JSON"""
        response = client.post("/analyze", data="invalid json")
        assert response.status_code == 422
        
    def test_malformed_payload(self):
        """Test handling of malformed payload"""
        response = client.post("/analyze", json={"invalid": "payload"})
        assert response.status_code == 422

if __name__ == "__main__":
    pytest.main([__file__, "-v"])

import logging
import os
from typing import Any, Dict, List

import uvicorn
from database import FeedbackAnalysis, close_db, get_db, init_db
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Insight-Agent API",
    description="AI-powered customer feedback analysis service",
    version="1.0.0"
)

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    try:
        await init_db()
        logger.info("Application started successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up database connections on shutdown"""
    await close_db()
    logger.info("Application shutdown complete")

class FeedbackRequest(BaseModel):
    text: str
    metadata: Dict[str, Any] = {}

class AnalysisResponse(BaseModel):
    analysis: Dict[str, Any]
    confidence: float
    timestamp: str

class AnalysisHistoryResponse(BaseModel):
    id: int
    text: str
    sentiment: str
    confidence: float
    created_at: str

@app.get("/health")
async def health_check():
    """Health check endpoint for Cloud Run"""
    return {"status": "healthy", "service": "insight-agent"}

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_feedback(request: FeedbackRequest, db: AsyncSession = Depends(get_db)):
    """
    Analyze customer feedback text and store results in database
    """
    try:
        # Basic sentiment analysis (MVP implementation)
        text = request.text.lower()
        
        # Simple keyword-based analysis
        positive_words = ["good", "great", "excellent", "amazing", "love", "perfect"]
        negative_words = ["bad", "terrible", "awful", "hate", "worst", "horrible"]
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        if positive_count > negative_count:
            sentiment = "positive"
            confidence = min(0.9, 0.5 + (positive_count * 0.1))
        elif negative_count > positive_count:
            sentiment = "negative"
            confidence = min(0.9, 0.5 + (negative_count * 0.1))
        else:
            sentiment = "neutral"
            confidence = 0.5
        
        analysis = {
            "sentiment": sentiment,
            "word_count": len(text.split()),
            "positive_indicators": positive_count,
            "negative_indicators": negative_count
        }
        
        from datetime import datetime
        timestamp = datetime.utcnow()
        
        # Store analysis in database
        db_analysis = FeedbackAnalysis(
            text=request.text,
            metadata=request.metadata,
            sentiment=sentiment,
            confidence=confidence,
            word_count=analysis["word_count"],
            positive_indicators=positive_count,
            negative_indicators=negative_count,
            created_at=timestamp
        )
        
        db.add(db_analysis)
        await db.commit()
        await db.refresh(db_analysis)
        
        return AnalysisResponse(
            analysis=analysis,
            confidence=confidence,
            timestamp=timestamp.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail="Analysis failed")

@app.get("/analyses", response_model=List[AnalysisHistoryResponse])
async def get_analysis_history(
    limit: int = 10,
    offset: int = 0,
    sentiment: str = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve analysis history with optional filtering
    """
    try:
        from sqlalchemy import desc, select
        
        query = select(FeedbackAnalysis).order_by(desc(FeedbackAnalysis.created_at))
        
        if sentiment:
            query = query.where(FeedbackAnalysis.sentiment == sentiment)
        
        query = query.offset(offset).limit(limit)
        
        result = await db.execute(query)
        analyses = result.scalars().all()
        
        return [
            AnalysisHistoryResponse(
                id=analysis.id,
                text=analysis.text[:100] + "..." if len(analysis.text) > 100 else analysis.text,
                sentiment=analysis.sentiment,
                confidence=analysis.confidence,
                created_at=analysis.created_at.isoformat()
            )
            for analysis in analyses
        ]
        
    except Exception as e:
        logger.error(f"Error retrieving analysis history: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis history")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
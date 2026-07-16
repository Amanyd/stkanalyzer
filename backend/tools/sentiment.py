import random
from typing import List, Dict, Any
import json
import logging
import asyncio

logger = logging.getLogger(__name__)

class SentimentTool:
    @staticmethod
    def analyze_sentiment(texts: List[str]) -> List[Dict[str, Any]]:
        """
        [REAL MODEL] Analyzes sentiment of given texts using Gemini LLM.
        """
        if not texts:
            return []
            
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import SystemMessage, HumanMessage
        from pydantic import BaseModel
        
        class SentimentScore(BaseModel):
            polarity: float
            label: str
            
        class SentimentResponse(BaseModel):
            results: List[SentimentScore]
            
        try:
            llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", temperature=0)
            structured_llm = llm.with_structured_output(SentimentResponse)
            
            prompt = f"Analyze the sentiment for the following {len(texts)} texts and return the polarity (-1.0 to 1.0) and label (positive/neutral/negative) for each one exactly in the same order.\n\nTexts:\n"
            for i, text in enumerate(texts):
                prompt += f"{i+1}. {text[:500]}\n"
                
            res = structured_llm.invoke([HumanMessage(content=prompt)])
            
            output = []
            for item in res.results:
                output.append({"polarity": item.polarity, "label": item.label})
                
            # If for some reason LLM returned fewer results, pad it
            while len(output) < len(texts):
                output.append({"polarity": 0.0, "label": "neutral"})
                
            return output[:len(texts)]
        except Exception as e:
            logger.error(f"Failed to analyze sentiment: {e}")
            return [{"polarity": 0.0, "label": "neutral"} for _ in texts]

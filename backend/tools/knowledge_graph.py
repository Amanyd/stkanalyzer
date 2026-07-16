import json
import yfinance as yf

class KnowledgeGraphTool:
    @staticmethod
    def get_company_relationships(entity_name: str) -> str:
        """
        Dynamically builds a mini knowledge graph (industry peers, sector, officers)
        for a company using real Yahoo Finance metadata.
        """
        ticker = entity_name.upper()
        if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
            ticker = f"{ticker}.NS"
            
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            if not info:
                return json.dumps({"error": f"Entity {ticker} not found."})
                
            relationships = []
            
            # Sector and Industry
            sector = info.get("sector")
            industry = info.get("industry")
            if sector:
                relationships.append({"entity": sector, "relation": "operates_in_sector", "direction": "outgoing"})
            if industry:
                relationships.append({"entity": industry, "relation": "operates_in_industry", "direction": "outgoing"})
                
            # Key Officers (Subsidiary/Management relationships)
            officers = info.get("companyOfficers", [])
            for officer in officers[:3]:
                relationships.append({"entity": officer.get("name"), "relation": "managed_by", "direction": "outgoing"})
                
            return json.dumps({"entity": ticker, "relationships": relationships})
            
        except Exception as e:
            return json.dumps({"error": f"Failed to build graph for {ticker}: {str(e)}"})

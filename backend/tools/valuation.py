from typing import Dict, Any

class ValuationTool:
    @staticmethod
    def calculate_piotroski_score(financials: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates a pseudo Piotroski F-Score to assess financial strength.
        Requires comprehensive financials from Yahoo Finance.
        """
        score = 0
        details = []
        try:
            inc_stmt = financials.get('income_statement', {})
            bal_sheet = financials.get('balance_sheet', {})
            cf_stmt = financials.get('cash_flow', {})
            
            # Simple heuristic since full multi-year data might be messy to parse deeply
            # We'll assign points if net income is positive and operating cash flow is positive
            net_income = inc_stmt.get('Net Income')
            if isinstance(net_income, dict):
                # get most recent year
                years = sorted(net_income.keys(), reverse=True)
                if years and net_income[years[0]] > 0:
                    score += 1
                    details.append("+1: Positive Net Income")
                else:
                    details.append("0: Negative or Missing Net Income")
                    
            ocf = cf_stmt.get('Operating Cash Flow')
            if isinstance(ocf, dict):
                years = sorted(ocf.keys(), reverse=True)
                if years and ocf[years[0]] > 0:
                    score += 1
                    details.append("+1: Positive Operating Cash Flow")
                else:
                    details.append("0: Negative or Missing Operating Cash Flow")

            details.append(f"Note: This is a partial Piotroski score (out of 2 calculated). Real score requires 2+ years of historical data.")
            
            # Scale up to 9 for the sake of the LLM prompt expecting 0-9
            final_score = int((score / 2.0) * 9) if score > 0 else 0
            
            return {"score": final_score, "details": details}
        except Exception as e:
            return {"error": f"Failed to calculate Piotroski: {str(e)}"}
    
    @staticmethod
    def calculate_graham_number(eps: float, bvps: float) -> float:
        """
        Calculates the Graham Number (Fair value for defensive investor).
        Formula: sqrt(22.5 * EPS * Book Value Per Share)
        """
        if eps is None or bvps is None or eps < 0 or bvps < 0:
            return 0.0
        return round((22.5 * eps * bvps) ** 0.5, 2)
        
    @staticmethod
    def calculate_dcf(free_cash_flow: float, growth_rate: float, discount_rate: float, terminal_growth: float, shares_outstanding: float, industry_wacc: float = 0.11, country_risk_premium: float = 0.02) -> float:
        """
        Simple 5-year DCF calculation incorporating Damodaran assumptions (CRP).
        """
        try:
            if free_cash_flow <= 0:
                return 0.0 # Negative FCF makes traditional DCF invalid
                
            # Adjust discount rate using CRP (Damodaran approach)
            adjusted_discount_rate = max(discount_rate, industry_wacc) + country_risk_premium
                
            present_value = 0
            # 5 years of projected cash flows
            for year in range(1, 6):
                projected_cf = free_cash_flow * ((1 + growth_rate) ** year)
                present_value += projected_cf / ((1 + adjusted_discount_rate) ** year)
                
            # Terminal Value
            terminal_value = (free_cash_flow * ((1 + growth_rate) ** 5) * (1 + terminal_growth)) / (adjusted_discount_rate - terminal_growth)
            present_terminal_value = terminal_value / ((1 + adjusted_discount_rate) ** 5)
            
            total_enterprise_value = present_value + present_terminal_value
            equity_value_per_share = total_enterprise_value / shares_outstanding
            
            return round(equity_value_per_share, 2)
        except Exception as e:
            return 0.0

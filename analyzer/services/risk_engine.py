class RiskEngine:

    @staticmethod
    def evaluate_clause(text: str, category: str):
        """
        Returns:
        {
            "risk_level": "Low/Medium/High",
            "risk_score": int,
            "reason": str
        }
        """

        text_lower = text.lower()

        # HIGH RISK CONDITIONS
        if "unlimited liability" in text_lower:
            return {
                "risk_level": "High",
                "risk_score": 25,
                "reason": "Unlimited liability detected"
            }

        if category == "Limitation of Liability" and "indirect damages" in text_lower:
            return {
                "risk_level": "High",
                "risk_score": 20,
                "reason": "Covers indirect damages exposure"
            }

        # MEDIUM RISK CONDITIONS
        if "immediate termination" in text_lower:
            return {
                "risk_level": "Medium",
                "risk_score": 10,
                "reason": "Immediate termination clause"
            }

        if category == "Payment Terms" and "interest" in text_lower:
            return {
                "risk_level": "Medium",
                "risk_score": 8,
                "reason": "Late payment interest clause"
            }

        # LOW RISK DEFAULT
        return {
            "risk_level": "Low",
            "risk_score": 2,
            "reason": "Standard clause"
        }

    @staticmethod
    def calculate_contract_risk(clause_results):
        total_score = sum(c["risk_score"] for c in clause_results)

        # Normalize to 0–100
        normalized = min(100, total_score)

        if normalized >= 60:
            overall = "High"
        elif normalized >= 30:
            overall = "Medium"
        else:
            overall = "Low"

        return normalized, overall
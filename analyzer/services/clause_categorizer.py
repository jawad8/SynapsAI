class ClauseCategorizer:

    CATEGORY_KEYWORDS = {
        "Definitions": ["definition", "means"],
        "Scope of Services": ["scope", "services", "deliverables"],
        "Payment Terms": ["payment", "invoice", "fees", "interest"],
        "Confidentiality": ["confidential", "non-disclosure"],
        "Indemnification": ["indemnify", "hold harmless"],
        "Limitation of Liability": ["liability", "damages", "unlimited"],
        "Termination": ["terminate", "termination", "breach"],
        "Governing Law": ["governing law", "jurisdiction"],
        "Dispute Resolution": ["arbitration", "dispute"]
    }

    @staticmethod
    def categorize(text: str):
        text_lower = text.lower()

        for category, keywords in ClauseCategorizer.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return category

        return "Other"
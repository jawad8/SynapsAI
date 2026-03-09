class MissingClauseDetector:

    REQUIRED_CLAUSES = [
        "Limitation of Liability",
        "Indemnification",
        "Termination",
        "Confidentiality",
        "Governing Law",
    ]

    @staticmethod
    def detect(existing_categories):
        missing = []

        for required in MissingClauseDetector.REQUIRED_CLAUSES:
            if required not in existing_categories:
                missing.append(required)

        return missing
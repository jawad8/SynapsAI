from rest_framework import serializers
from .models import Contract, Clause


class ContractUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = ["id", "name", "file"]


class ClauseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clause
        fields = [
            "id",
            "text",
            "category",
            "risk_level",
            "risk_score",
            "risk_reason",
            "confidence_score",
            "page_number",
            "anchor_text",
            "explanation",
        ]


class ContractSerializer(serializers.ModelSerializer):
    clauses = ClauseSerializer(many=True, read_only=True)
    pdf_url = serializers.SerializerMethodField()

    class Meta:
        model = Contract
        fields = [
            "id",
            "name",
            "file",
            "pdf_url",
            "uploaded_at",
            "risk_score",
            "overall_risk",
            "missing_clauses",
            "clauses",
        ]

    def get_pdf_url(self, obj):
        request = self.context.get("request")

        f = obj.pdf_file or obj.file
        if not f:
            return None

        return request.build_absolute_uri(f.url) if request else f.url
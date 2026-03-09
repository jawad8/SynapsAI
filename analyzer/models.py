from django.db import models
from django.contrib.auth.models import User

# analyzer/models.py

class Contract(models.Model):
    name = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    file = models.FileField(upload_to="contracts/original/")
    pdf_file = models.FileField(
        upload_to="contracts/pdf/",
        null=True,
        blank=True
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)
    risk_score = models.FloatField(null=True, blank=True)
    overall_risk = models.CharField(max_length=50, null=True, blank=True)
    missing_clauses = models.JSONField(default=list, blank=True)


# analyzer/models.py  (only Clause changes shown)
class Clause(models.Model):
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="clauses")
    text = models.TextField()
    category = models.CharField(max_length=100, blank=True, null=True)

    risk_level = models.CharField(max_length=50, blank=True, null=True)
    risk_score = models.IntegerField(blank=True, null=True)
    risk_reason = models.TextField(blank=True, null=True)

    confidence_score = models.FloatField(blank=True, null=True)

    # ✅ NEW: PDF navigation support
    page_number = models.IntegerField(blank=True, null=True)       # 1-based
    anchor_text = models.CharField(max_length=240, blank=True, null=True)  # short snippet

    explanation = models.TextField(blank=True, null=True)
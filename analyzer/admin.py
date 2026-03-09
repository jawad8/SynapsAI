from django.contrib import admin
from .models import Contract, Clause


class ClauseInline(admin.TabularInline):
    model = Clause
    extra = 0
    readonly_fields = (
        "category",
        "risk_level",
        "risk_score",
        "risk_reason",
        "explanation",
    )


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "uploaded_at", "risk_score", "overall_risk")
    search_fields = ("name",)
    inlines = [ClauseInline]


@admin.register(Clause)
class ClauseAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "contract",
        "category",
        "risk_level",
        "risk_score",
    )
    search_fields = ("category", "risk_level")
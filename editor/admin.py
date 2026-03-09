# editor/admin.py
from django.contrib import admin
from django.utils.html import format_html

from .models import (
    EditorDocument,
    EditorVersion,
    EditorBlock,
    Suggestion,
    CommentThread,
    Comment,
)


# ---------- Inlines ----------

class EditorBlockInline(admin.TabularInline):
    model = EditorBlock
    extra = 0
    fields = ("order", "block_type", "preview_text")
    readonly_fields = ("preview_text",)
    ordering = ("order",)
    show_change_link = True

    @admin.display(description="Preview")
    def preview_text(self, obj: EditorBlock):
        txt = (obj.text or "").strip()
        if len(txt) > 120:
            txt = txt[:120] + "…"
        return txt


class EditorVersionInline(admin.TabularInline):
    model = EditorVersion
    extra = 0
    fields = ("version_number", "message", "created_by", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("-version_number",)
    show_change_link = True


class SuggestionInline(admin.TabularInline):
    model = Suggestion
    extra = 0
    fields = ("version", "block", "status", "short_proposal", "created_at")
    readonly_fields = ("created_at", "short_proposal")
    ordering = ("-created_at",)
    show_change_link = True

    @admin.display(description="Proposal")
    def short_proposal(self, obj: Suggestion):
        txt = (obj.proposal_text or "").strip()
        if len(txt) > 80:
            txt = txt[:80] + "…"
        return txt


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    fields = ("short_body", "created_by", "created_at")
    readonly_fields = ("created_at", "short_body")
    ordering = ("created_at",)

    @admin.display(description="Comment")
    def short_body(self, obj: Comment):
        txt = (obj.body or "").strip()
        if len(txt) > 120:
            txt = txt[:120] + "…"
        return txt


# ---------- Admin registrations ----------

@admin.register(EditorDocument)
class EditorDocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "status", "source_document_id", "created_by", "created_at", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "source_document_id")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"

    inlines = [EditorVersionInline, SuggestionInline]

    fieldsets = (
        ("Core", {"fields": ("title", "status", "source_document_id")}),
        ("Audit", {"fields": ("created_by", "created_at", "updated_at")}),
    )


@admin.register(EditorVersion)
class EditorVersionAdmin(admin.ModelAdmin):
    list_display = ("id", "editor_document", "version_number", "message", "created_by", "created_at", "block_count")
    list_filter = ("created_at",)
    search_fields = ("editor_document__title", "message")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"

    inlines = [EditorBlockInline]

    @admin.display(description="Blocks")
    def block_count(self, obj: EditorVersion):
        return obj.blocks.count()


@admin.register(EditorBlock)
class EditorBlockAdmin(admin.ModelAdmin):
    list_display = ("id", "version", "order", "block_type", "short_text", "html_badge")
    list_filter = ("block_type",)
    search_fields = ("text", "html")
    ordering = ("version", "order")

    fields = ("version", "order", "block_type", "text", "html")
    list_select_related = ("version", "version__editor_document")

    @admin.display(description="Text")
    def short_text(self, obj: EditorBlock):
        txt = (obj.text or "").strip()
        if len(txt) > 120:
            txt = txt[:120] + "…"
        return txt

    @admin.display(description="HTML")
    def html_badge(self, obj: EditorBlock):
        has_html = bool((obj.html or "").strip())
        color = "#22c55e" if has_html else "#ef4444"
        label = "yes" if has_html else "no"
        return format_html('<span style="padding:2px 8px;border-radius:10px;background:{};color:white;">{}</span>', color, label)


@admin.register(Suggestion)
class SuggestionAdmin(admin.ModelAdmin):
    list_display = ("id", "editor_document", "version", "block", "status", "short_selected", "short_proposal", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("proposal_text", "selected_text", "rationale", "editor_document__title")
    readonly_fields = ("created_at", "decided_at")
    date_hierarchy = "created_at"
    list_select_related = ("editor_document", "version", "block")

    fieldsets = (
        ("Links", {"fields": ("editor_document", "version", "block")}),
        ("Content", {"fields": ("selected_text", "proposal_text", "rationale")}),
        ("Status", {"fields": ("status", "created_by", "created_at", "decided_by", "decided_at")}),
    )

    @admin.display(description="Selected")
    def short_selected(self, obj: Suggestion):
        txt = (obj.selected_text or "").strip()
        if len(txt) > 80:
            txt = txt[:80] + "…"
        return txt

    @admin.display(description="Proposal")
    def short_proposal(self, obj: Suggestion):
        txt = (obj.proposal_text or "").strip()
        if len(txt) > 80:
            txt = txt[:80] + "…"
        return txt


@admin.register(CommentThread)
class CommentThreadAdmin(admin.ModelAdmin):
    list_display = ("id", "editor_document", "version", "block", "title", "is_resolved", "created_by", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("title", "editor_document__title")
    readonly_fields = ("created_at", "resolved_at")
    date_hierarchy = "created_at"
    list_select_related = ("editor_document", "version", "block")

    inlines = [CommentInline]

    fieldsets = (
        ("Links", {"fields": ("editor_document", "version", "block")}),
        ("Thread", {"fields": ("title", "is_resolved")}),
        ("Audit", {"fields": ("created_by", "created_at", "resolved_by", "resolved_at")}),
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "thread", "short_body", "created_by", "created_at")
    list_filter = ("created_at",)
    search_fields = ("body", "thread__title")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    list_select_related = ("thread", "thread__editor_document")

    @admin.display(description="Body")
    def short_body(self, obj: Comment):
        txt = (obj.body or "").strip()
        if len(txt) > 120:
            txt = txt[:120] + "…"
        return txt
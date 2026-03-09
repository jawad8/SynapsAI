from django.conf import settings
from django.db import models
from django.utils import timezone


class EditorDocument(models.Model):
    """
    Workspace for editing a source contract/document (DOCX first).
    We keep source_document_id as an integer so we don't hard-couple
    to analyzer.Contract right now (you can FK later).
    """
    STATUS_CHOICES = (
        ("active", "Active"),
        ("archived", "Archived"),
    )

    source_document_id = models.IntegerField(null=True, blank=True, db_index=True)
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="active")

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)


class EditorVersion(models.Model):
    """
    Versioned editor state. Blocks belong to a version.
    """
    editor_document = models.ForeignKey(EditorDocument, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField(default=1)
    message = models.CharField(max_length=512, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ("editor_document", "version_number")
        ordering = ["-version_number", "-created_at"]


class EditorBlock(models.Model):
    """
    MVP: paragraph-level blocks (works for DOCX and later PDF-extracted text too).
    """
    BLOCK_TYPE_CHOICES = (
        ("paragraph", "Paragraph"),
        ("heading", "Heading"),
        ("list_item", "List Item"),
        ("other", "Other"),
    )

    version = models.ForeignKey(EditorVersion, on_delete=models.CASCADE, related_name="blocks")
    order = models.PositiveIntegerField(db_index=True)
    block_type = models.CharField(max_length=32, choices=BLOCK_TYPE_CHOICES, default="paragraph")

    text = models.TextField(blank=True, default="")
    html = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["order"]
        indexes = [models.Index(fields=["version", "order"])]


class Suggestion(models.Model):
    """
    AI suggested edit anchored to a block.
    """
    STATUS_CHOICES = (
        ("open", "Open"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    )

    editor_document = models.ForeignKey(EditorDocument, on_delete=models.CASCADE, related_name="suggestions")
    version = models.ForeignKey(EditorVersion, on_delete=models.CASCADE, related_name="suggestions")
    block = models.ForeignKey(EditorBlock, on_delete=models.CASCADE, related_name="suggestions")

    selected_text = models.TextField(blank=True, default="")
    proposal_text = models.TextField()
    rationale = models.TextField(blank=True, default="")

    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="open")

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="suggestions_created"
    )
    created_at = models.DateTimeField(default=timezone.now)

    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="suggestions_decided"
    )
    decided_at = models.DateTimeField(null=True, blank=True)


class CommentThread(models.Model):
    editor_document = models.ForeignKey(EditorDocument, on_delete=models.CASCADE, related_name="comment_threads")
    version = models.ForeignKey(EditorVersion, on_delete=models.CASCADE, related_name="comment_threads")
    block = models.ForeignKey(EditorBlock, on_delete=models.CASCADE, related_name="comment_threads")

    title = models.CharField(max_length=255, blank=True, default="")
    is_resolved = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="comment_threads_resolved"
    )
    resolved_at = models.DateTimeField(null=True, blank=True)


class Comment(models.Model):
    thread = models.ForeignKey(CommentThread, on_delete=models.CASCADE, related_name="comments")
    body = models.TextField()

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)
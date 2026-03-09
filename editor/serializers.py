from rest_framework import serializers
from .models import EditorDocument, EditorVersion, EditorBlock, Suggestion, CommentThread, Comment


class EditorBlockSerializer(serializers.ModelSerializer):
    class Meta:
        model = EditorBlock
        fields = ["id", "order", "block_type", "text", "html"]


class EditorVersionSerializer(serializers.ModelSerializer):
    blocks = EditorBlockSerializer(many=True, read_only=True)

    class Meta:
        model = EditorVersion
        fields = ["id", "editor_document", "version_number", "message", "created_at", "blocks"]


class EditorDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = EditorDocument
        fields = ["id", "source_document_id", "title", "status", "created_at", "updated_at"]


class SuggestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Suggestion
        fields = [
            "id", "editor_document", "version", "block",
            "selected_text", "proposal_text", "rationale",
            "status", "created_at", "decided_at",
        ]
        read_only_fields = ["status", "created_at", "decided_at"]


class SuggestionDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["accept", "reject"])


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["id", "thread", "body", "created_at"]
        read_only_fields = ["created_at"]


class CommentThreadSerializer(serializers.ModelSerializer):
    comments = CommentSerializer(many=True, read_only=True)

    class Meta:
        model = CommentThread
        fields = ["id", "editor_document", "version", "block", "title", "is_resolved", "created_at", "comments"]
        read_only_fields = ["is_resolved", "created_at"]
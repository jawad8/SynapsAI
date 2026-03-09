from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response

from .models import EditorDocument, EditorVersion, EditorBlock, Suggestion, CommentThread, Comment
from .serializers import (
    EditorDocumentSerializer, EditorVersionSerializer, EditorBlockSerializer,
    SuggestionSerializer, SuggestionDecisionSerializer,
    CommentThreadSerializer, CommentSerializer
)
from .services.docx_to_blocks import docx_bytes_to_html, html_to_blocks


class EditorDocumentViewSet(viewsets.ModelViewSet):
    queryset = EditorDocument.objects.all().order_by("-created_at")
    serializer_class = EditorDocumentSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @action(detail=False, methods=["post"], url_path="create-from-docx")
    @transaction.atomic
    def create_from_docx(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response({"detail": "file is required (DOCX)."}, status=status.HTTP_400_BAD_REQUEST)

        title = request.data.get("title") or getattr(uploaded, "name", "Untitled DOCX")
        source_document_id = request.data.get("source_document_id")
        try:
            source_document_id = int(source_document_id) if source_document_id not in (None, "",) else None
        except ValueError:
            return Response({"detail": "source_document_id must be an integer."}, status=status.HTTP_400_BAD_REQUEST)

        doc = EditorDocument.objects.create(
            title=title,
            source_document_id=source_document_id,
            created_by=request.user if request.user.is_authenticated else None,
        )

        version = EditorVersion.objects.create(
            editor_document=doc,
            version_number=1,
            message="Initial import from DOCX",
            created_by=request.user if request.user.is_authenticated else None,
        )

        docx_bytes = uploaded.read()
        html = docx_bytes_to_html(docx_bytes)
        blocks = html_to_blocks(html)

        EditorBlock.objects.bulk_create([
            EditorBlock(
                version=version,
                order=b.order,
                block_type=b.block_type,
                text=b.text,
                html=b.html,
            )
            for b in blocks
        ])

        return Response(
            {"editor_document": EditorDocumentSerializer(doc).data, "version": EditorVersionSerializer(version).data},
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["get"], url_path="latest")
    def latest(self, request, pk=None):
        doc = self.get_object()
        version = doc.versions.first()
        if not version:
            return Response({"detail": "No versions found."}, status=status.HTTP_404_NOT_FOUND)

        suggestions = Suggestion.objects.filter(editor_document=doc, version=version).order_by("-created_at")
        threads = CommentThread.objects.filter(editor_document=doc, version=version).order_by("-created_at")

        return Response({
            "editor_document": EditorDocumentSerializer(doc).data,
            "version": EditorVersionSerializer(version).data,
            "suggestions": SuggestionSerializer(suggestions, many=True).data,
            "comment_threads": CommentThreadSerializer(threads, many=True).data,
        })


class EditorBlockViewSet(viewsets.ModelViewSet):
    queryset = EditorBlock.objects.select_related("version", "version__editor_document").all()
    serializer_class = EditorBlockSerializer
    parser_classes = [JSONParser]

    @action(detail=False, methods=["post"], url_path="bulk-save")
    @transaction.atomic
    def bulk_save(self, request):
        version_id = request.data.get("version_id")
        blocks = request.data.get("blocks", [])
        if not version_id or not isinstance(blocks, list):
            return Response({"detail": "version_id and blocks[] required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            version = EditorVersion.objects.get(id=int(version_id))
        except Exception:
            return Response({"detail": "Invalid version_id."}, status=status.HTTP_400_BAD_REQUEST)

        block_map = {b.id: b for b in EditorBlock.objects.filter(version=version)}
        updated = 0

        for b in blocks:
            block_id = b.get("id")
            if not block_id:
                continue
            block_obj = block_map.get(int(block_id))
            if not block_obj:
                continue

            if "html" in b:
                block_obj.html = b["html"] or ""
            if "text" in b:
                block_obj.text = b["text"] or ""

            block_obj.save(update_fields=["html", "text"])
            updated += 1

        return Response({"updated": updated}, status=status.HTTP_200_OK)


class SuggestionViewSet(viewsets.ModelViewSet):
    queryset = Suggestion.objects.select_related("editor_document", "version", "block").all().order_by("-created_at")
    serializer_class = SuggestionSerializer
    parser_classes = [JSONParser]

    @action(detail=True, methods=["post"], url_path="decide")
    @transaction.atomic
    def decide(self, request, pk=None):
        suggestion = self.get_object()
        ser = SuggestionDecisionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        decision = ser.validated_data["decision"]

        if suggestion.status != "open":
            return Response({"detail": "Suggestion already decided."}, status=status.HTTP_400_BAD_REQUEST)

        if decision == "reject":
            suggestion.status = "rejected"
            suggestion.decided_at = timezone.now()
            suggestion.decided_by = request.user if request.user.is_authenticated else None
            suggestion.save(update_fields=["status", "decided_at", "decided_by"])
            return Response({"status": "rejected"}, status=status.HTTP_200_OK)

        block = suggestion.block
        selected = (suggestion.selected_text or "").strip()
        proposal = suggestion.proposal_text or ""

        if selected and selected in (block.text or ""):
            block.text = (block.text or "").replace(selected, proposal, 1)
            safe_text = block.text.replace("<", "&lt;").replace(">", "&gt;")
            block.html = f"<p>{safe_text}</p>"
        else:
            block.text = proposal
            safe_text = proposal.replace("<", "&lt;").replace(">", "&gt;")
            block.html = f"<p>{safe_text}</p>"

        block.save(update_fields=["text", "html"])

        suggestion.status = "accepted"
        suggestion.decided_at = timezone.now()
        suggestion.decided_by = request.user if request.user.is_authenticated else None
        suggestion.save(update_fields=["status", "decided_at", "decided_by"])

        return Response({"status": "accepted", "block": EditorBlockSerializer(block).data}, status=status.HTTP_200_OK)


class CommentThreadViewSet(viewsets.ModelViewSet):
    queryset = CommentThread.objects.select_related("editor_document", "version", "block").all().order_by("-created_at")
    serializer_class = CommentThreadSerializer
    parser_classes = [JSONParser]

    @action(detail=True, methods=["post"], url_path="resolve")
    @transaction.atomic
    def resolve(self, request, pk=None):
        thread = self.get_object()
        if thread.is_resolved:
            return Response({"detail": "Already resolved."}, status=status.HTTP_400_BAD_REQUEST)

        thread.is_resolved = True
        thread.resolved_at = timezone.now()
        thread.resolved_by = request.user if request.user.is_authenticated else None
        thread.save(update_fields=["is_resolved", "resolved_at", "resolved_by"])
        return Response({"resolved": True}, status=status.HTTP_200_OK)


class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.select_related("thread").all().order_by("-created_at")
    serializer_class = CommentSerializer
    parser_classes = [JSONParser]
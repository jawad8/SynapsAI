from rest_framework.routers import DefaultRouter
from .views import (
    EditorDocumentViewSet,
    EditorBlockViewSet,
    SuggestionViewSet,
    CommentThreadViewSet,
    CommentViewSet,
)

router = DefaultRouter()
router.register(r"documents", EditorDocumentViewSet, basename="editor-documents")
router.register(r"blocks", EditorBlockViewSet, basename="editor-blocks")
router.register(r"suggestions", SuggestionViewSet, basename="editor-suggestions")
router.register(r"comment-threads", CommentThreadViewSet, basename="editor-comment-threads")
router.register(r"comments", CommentViewSet, basename="editor-comments")

urlpatterns = router.urls
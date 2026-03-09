from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from analyzer.views import (
    ContractUploadView,
    ContractListView,
    ContractDetailView,
    RegisterView,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # JWT AUTH
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # REGISTER
    path('api/register/', RegisterView.as_view(), name='register'),
    path("api/editor/", include("editor.urls")),
    # CONTRACT APIs
    path('api/upload/', ContractUploadView.as_view()),
    path('api/contracts/', ContractListView.as_view()),
    path("api/contracts/<int:contract_id>/",ContractDetailView.as_view(),),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
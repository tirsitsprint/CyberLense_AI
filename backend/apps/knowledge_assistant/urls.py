from django.urls import path

from .views import AskKnowledgeView, KnowledgeDocumentDetailView, KnowledgeDocumentListCreateView

urlpatterns = [
    path("documents/", KnowledgeDocumentListCreateView.as_view(), name="knowledge-docs"),
    path("documents/<uuid:pk>/", KnowledgeDocumentDetailView.as_view(), name="knowledge-doc-detail"),
    path("ask/", AskKnowledgeView.as_view(), name="knowledge-ask"),
]

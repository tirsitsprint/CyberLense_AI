from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRoleOrReadOnly

from .models import KnowledgeDocument
from .rag_service import answer_question, index_document


class KnowledgeDocumentSerializer(serializers.ModelSerializer):
    chunk_count = serializers.IntegerField(source="chunks.count", read_only=True)

    class Meta:
        model = KnowledgeDocument
        fields = [
            "id",
            "title",
            "doc_type",
            "source_name",
            "version_label",
            "content",
            "is_approved",
            "chunk_count",
            "uploaded_at",
        ]
        read_only_fields = ["id", "chunk_count", "uploaded_at"]


class KnowledgeDocumentListCreateView(generics.ListCreateAPIView):
    queryset = KnowledgeDocument.objects.all()
    serializer_class = KnowledgeDocumentSerializer
    permission_classes = [IsAdminRoleOrReadOnly]

    def perform_create(self, serializer):
        doc = serializer.save(uploaded_by=self.request.user)
        index_document(doc)


class KnowledgeDocumentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = KnowledgeDocument.objects.all()
    serializer_class = KnowledgeDocumentSerializer
    permission_classes = [IsAdminRoleOrReadOnly]

    def perform_update(self, serializer):
        doc = serializer.save()
        index_document(doc)


class AskKnowledgeView(APIView):
    def post(self, request):
        question = str(request.data.get("question", ""))
        top_k = int(request.data.get("top_k", 3))
        result = answer_question(question=question, top_k=max(1, min(top_k, 8)))
        return Response(result, status=status.HTTP_200_OK)

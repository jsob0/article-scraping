from urllib.parse import urlparse

from rest_framework import generics

from .models import Article
from .serializers import ArticleDetailSerializer, ArticleListSerializer


class ArticleListView(generics.ListAPIView):
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        if source := self.request.query_params.get("source", None):
            parsed = urlparse(
                source if source.startswith("http") else f"https://{source}"
            )
            domain = parsed.netloc or source

            return Article.objects.filter(
                source_url__iregex=rf"https?://([^/]*\.)?{domain}/"
            )
        return Article.objects.all()


class ArticleDetailView(generics.RetrieveAPIView):
    queryset = Article.objects.all()
    serializer_class = ArticleDetailSerializer

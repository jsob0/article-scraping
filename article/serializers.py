from rest_framework import serializers

from .models import Article


class ArticleListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ("pk", "title", "text_content", "source_url", "publish_date")
        ordering = ("-publish_date",)


class ArticleDetailSerializer(ArticleListSerializer):
    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + (
            "html_content",
            "last_scraped_at",
            "checksum",
        )

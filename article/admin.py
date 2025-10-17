from django.contrib import admin

from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "source_url", "publish_date")
    list_filter = ("publish_date",)
    search_fields = ("title", "source_url")
    readonly_fields = ("last_scraped_at", "checksum")

    fieldsets = (
        (None, {"fields": ("title",)}),
        ("Content", {"fields": ("html_content", "text_content")}),
        ("URL", {"fields": ("source_url",)}),
        ("Dates", {"fields": ("publish_date", "last_scraped_at")}),
        ("Other", {"fields": ("checksum",)}),
    )

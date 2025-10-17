import hashlib

from django.db import models


class Article(models.Model):
    title = models.CharField(max_length=300)
    html_content = models.TextField()
    text_content = models.TextField()
    source_url = models.URLField(unique=True)
    publish_date = models.DateTimeField(null=True, blank=True)

    last_scraped_at = models.DateTimeField(auto_now=True)
    checksum = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
        help_text=(
            "SHA256 hash of the article content, used to detect changes between "
            "versions."
        ),
    )

    class Meta:
        ordering = ("-publish_date",)

    def __str__(self):
        return str(self.title)

    def save(self, *args, **kwargs):
        self.checksum = self.calculate_checksum(
            self.title, self.html_content, self.source_url
        )
        return super().save(*args, **kwargs)

    @staticmethod
    def calculate_checksum(title, html_content, url):
        hash_input = (title + html_content + url).encode("utf-8")
        return hashlib.sha256(hash_input).hexdigest()

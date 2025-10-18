import asyncio
import logging

import newspaper
import pytz
from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from article.models import Article
from article.services.playwright_fetcher import PlaywrightFetcher

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Scrapes articles and adds them to the database or updates them"

    def handle(self, *args, **options):
        asyncio.run(self.async_handle(*args, **options))

    async def async_handle(self, *args, **options):
        article_urls = getattr(settings, "ARTICLE_URLS", [])
        article_count = len(article_urls)

        async with PlaywrightFetcher() as fetcher:
            for i, url in enumerate(article_urls):
                logger.info("Scraping article %d/%d...", i + 1, article_count)

                try:
                    html_content, source_url = await fetcher.fetch(url)
                except Exception as e:
                    logger.warning("Skipping %s: %s", url, e)
                    continue

                article = newspaper.article(source_url, input_html=html_content)

                await self.save_or_update_article(article, source_url)

    @sync_to_async
    def save_or_update_article(self, article, source_url):
        if publish_date := article.publish_date:
            if publish_date.tzinfo is None:
                publish_date = timezone.make_aware(publish_date, timezone=pytz.UTC)

        existing_article = Article.objects.filter(source_url=source_url).first()
        if existing_article:
            article_checksum = Article.calculate_checksum(
                article.title, article.article_html, source_url
            )

            if article_checksum != existing_article.checksum:
                existing_article.title = article.title
                existing_article.html_content = article.article_html
                existing_article.text_content = article.text
                existing_article.publish_date = publish_date
                existing_article.checksum = article_checksum
                existing_article.save()
        else:
            Article.objects.create(
                title=article.title,
                html_content=article.article_html,
                text_content=article.text,
                source_url=source_url,
                publish_date=publish_date,
            )

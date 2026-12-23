from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page

# No links, images, embeds or documents: nothing that needs an upload or a chooser.
RICH_TEXT_FEATURES = ["h2", "h3", "bold", "italic", "ol", "ul"]


class HomePage(Page):
    intro = models.TextField(blank=True)
    content_panels = Page.content_panels + [FieldPanel("intro")]
    parent_page_types = ["wagtailcore.Page"]
    subpage_types = ["cms.ArticlePage"]
    max_count = 1


class ArticlePage(Page):
    body = RichTextField(features=RICH_TEXT_FEATURES)
    content_panels = Page.content_panels + [FieldPanel("body")]
    parent_page_types = ["cms.HomePage", "cms.ArticlePage"]
    subpage_types = ["cms.ArticlePage"]

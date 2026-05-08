from django.dispatch import receiver
from django.db.models.signals import post_save
from django.conf import settings
from django.core.mail import send_mail
from .models import Article
import requests


@receiver(post_save, sender=Article)
def article_post_save(sender, instance, created, **kwargs):
    # If the article was just approved, notify subscribers
    if not created and instance.approved:
        # check a flag in settings to skip external effects during tests
        if not getattr(settings, 'NEWS_NOTIFY_ENABLED', True):
            return

        # gather subscribers: users subscribed to the publisher or to the author
        publisher_subs = []
        author_subs = []
        if instance.publisher:
            publisher_subs = list(instance.publisher.subscribed_readers.all())
        author_subs = list(instance.author.journalist_subscribers.all())

        recipients = set()
        for u in publisher_subs + author_subs:
            if u.email:
                recipients.add(u.email)

        # send email in a simple loop; in production this should be backgrounded
        subject = f"New article published: {instance.title}"
        message = f"{instance.title}\n\n{instance.content[:200]}...\n\nRead more in the app."
        for email in recipients:
            try:
                send_mail(subject, message, None, [email], fail_silently=True)
            except Exception:
                pass

        # Post to X/Twitter if enabled
        if getattr(settings, 'TWITTER_ENABLED', False):
            try:
                # Basic POST to a helper endpoint (this should use authenticated API in production)
                text = f"New article: {instance.title} — {instance.content[:200]}"
                # The real implementation should use proper OAuth and media upload where needed
                requests.post('https://api.example.com/post_article', json={'text': text}, timeout=5)
            except Exception:
                pass
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings

ROLE_CHOICES = (
    ('reader', 'Reader'),
    ('journalist', 'Journalist'),
    ('editor', 'Editor'),
)


class CustomUser(AbstractUser):
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='reader')

    # Reader fields
    subscriptions_publishers = models.ManyToManyField('news.Publisher', blank=True, related_name='subscribed_readers')
    subscriptions_journalists = models.ManyToManyField('self', blank=True, symmetrical=False, related_name='journalist_subscribers')

    # For journalist role, their independent articles/newsletters are reverse relations from Article/Newsletter

    def save(self, *args, **kwargs):
        # Enforce that reader-only fields are cleared for non-readers
        if self.role != 'reader':
            # clear subscriptions for non-readers
            super().save(*args, **kwargs)  # save first to ensure m2m can be altered
            self.subscriptions_publishers.clear()
            self.subscriptions_journalists.clear()
        else:
            # for readers, no change to journalist-specific relations (they are reverse relations)
            super().save(*args, **kwargs)

    def __str__(self):
        return self.username

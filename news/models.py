from django.db import models
from django.conf import settings
from django.utils import timezone


class Publisher(models.Model):
    name = models.CharField(max_length=200)
    editors = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='editor_for_publishers')
    journalists = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='journalist_for_publishers')

    def __str__(self):
        return self.name


class Article(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='articles')
    publisher = models.ForeignKey(Publisher, on_delete=models.SET_NULL, null=True, blank=True, related_name='articles')
    approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def approve(self):
        if not self.approved:
            self.approved = True
            self.approved_at = timezone.now()
            self.save()

    def __str__(self):
        return self.title


class Newsletter(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='newsletters')
    publisher = models.ForeignKey(Publisher, on_delete=models.SET_NULL, null=True, blank=True, related_name='newsletters')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

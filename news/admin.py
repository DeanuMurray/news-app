from django.contrib import admin
from .models import Article, Publisher, Newsletter


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ('name',)
    filter_horizontal = ('editors', 'journalists')


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'publisher', 'approved', 'approved_at', 'created_at')
    list_filter = ('approved', 'created_at', 'publisher')
    search_fields = ('title', 'content', 'author__username')
    readonly_fields = ('approved_at', 'created_at', 'updated_at')
    fieldsets = (
        ('Basic Info', {'fields': ('title', 'content', 'author', 'publisher')}),
        ('Status', {'fields': ('approved', 'approved_at')}),
        ('Metadata', {'fields': ('created_at', 'updated_at')}),
    )

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.approved:
            return self.readonly_fields + ('title', 'content', 'author', 'publisher')
        return self.readonly_fields


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'publisher', 'created_at')
    list_filter = ('created_at', 'publisher')
    search_fields = ('title', 'content', 'author__username')
    readonly_fields = ('created_at',)

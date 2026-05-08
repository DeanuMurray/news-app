from django.urls import path, include
from django.contrib import admin
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('news/', include('news.urls', namespace='news')),
    path('api/', include(('news.api.urls', 'news-api'), namespace='news-api')),
    # Default URL: redirect root to the article list
    path('', RedirectView.as_view(url='/news/', permanent=False)),
]

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from blog import views as blog_views

urlpatterns = [
    # Custom admin routes - placed BEFORE the Django admin
    path('admin/dashboard/', blog_views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/', blog_views.user_management, name='user_management'),
    path('admin/analytics/', blog_views.admin_analytics, name='admin_analytics'),
    path('admin/post/create/', blog_views.create_post, name='admin_create_post'),
    path('admin/post/edit/<int:post_id>/', blog_views.edit_post, name='admin_edit_post'),
    path('admin/post/delete/<int:post_id>/', blog_views.delete_post, name='admin_delete_post'),
    
    # Django admin (should come after your custom admin routes)
    path('admin/', admin.site.urls),
    
    # Main blog routes
    path('', include('blog.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
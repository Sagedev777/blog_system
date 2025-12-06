from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing_page'),
    path('post/<int:post_id>/', views.post_detail, name='post_detail'),
    path('post/<int:post_id>/like/', views.like_post, name='like_post'),
    path('post/<int:post_id>/comment/', views.add_comment, name='add_comment'),
    
    # Authentication
    path('register/', views.register, name='register'),
    path('profile/', views.profile, name='profile'),
    
    # User dashboard
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('dashboard/post/create/', views.create_post, name='create_post'),
    path('dashboard/post/edit/<int:post_id>/', views.edit_post, name='edit_post'),
    path('dashboard/post/delete/<int:post_id>/', views.delete_post, name='delete_post'),
]
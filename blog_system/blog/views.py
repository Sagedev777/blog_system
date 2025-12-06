from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone
import random
from .models import Post, Like, Comment, UserProfile
from .forms import PostForm, CommentForm, UserRegistrationForm, UserProfileForm, UserUpdateForm
from django.contrib.auth.models import User
def is_admin(user):
    return user.is_authenticated and user.is_staff

def is_author(user):
    return user.is_authenticated

def landing_page(request):
    # Get all published posts and shuffle them
    posts = list(Post.objects.filter(published=True))
    random.shuffle(posts)
    
    # Add counts for logged-in users
    for post in posts:
        if request.user.is_authenticated:
            post.likes_count_display = post.likes_count()
            post.comments_count_display = post.comments_count()
        else:
            post.likes_count_display = None
            post.comments_count_display = None
    
    return render(request, 'blog/landing_page.html', {'posts': posts})

def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id, published=True)
    comments = Comment.objects.filter(post=post)
    comment_form = CommentForm()
    
    # Get like status for current user
    user_has_liked = False
    user_ip = get_client_ip(request)
    if user_ip:
        user_has_liked = Like.objects.filter(
            post=post, 
            user_ip=user_ip
        ).exists()
    
    context = {
        'post': post,
        'comments': comments,
        'comment_form': comment_form,
        'user_has_liked': user_has_liked,
        'likes_count': post.likes_count() if request.user.is_authenticated else None,
        'comments_count': post.comments_count() if request.user.is_authenticated else None,
    }
    
    return render(request, 'blog/post_detail.html', context)

@require_POST
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    user_ip = get_client_ip(request)
    
    if not user_ip:
        return JsonResponse({
            'success': False,
            'message': 'Could not determine your IP address'
        })
    
    like, created = Like.objects.get_or_create(
        post=post,
        user_ip=user_ip,
        defaults={'created_at': timezone.now()}
    )
    
    if not created:
        like.delete()
    
    likes_count = post.likes_count()
    
    return JsonResponse({
        'success': True,
        'action': 'liked' if created else 'unliked',
        'likes_count': likes_count,
    })

@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.created_at = timezone.now()
        comment.save()
        
        return JsonResponse({
            'success': True,
            'comment': {
                'text': comment.text,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')
            }
        })
    
    return JsonResponse({
        'success': False,
        'errors': form.errors
    })

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Create user profile
            UserProfile.objects.create(user=user)
            
            # Log the user in
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            
            messages.success(request, f'Account created for {username}!')
            return redirect('landing_page')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'blog/register.html', {'form': form})

@login_required
def profile(request):
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = UserProfileForm(request.POST, request.FILES, instance=user_profile)
        
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, 'Your profile has been updated!')
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = UserProfileForm(instance=user_profile)
    
    # Get user's posts
    user_posts = Post.objects.filter(author=request.user).order_by('-created_at')[:5]
    
    context = {
        'u_form': u_form,
        'p_form': p_form,
        'user_posts': user_posts,
        'user_profile': user_profile
    }
    
    return render(request, 'blog/profile.html', context)

@login_required
def user_dashboard(request):
    # Get user's posts
    user_posts = Post.objects.filter(author=request.user).order_by('-created_at')
    
    # Add counts to posts
    for post in user_posts:
        post.likes_count_display = post.likes_count()
        post.comments_count_display = post.comments_count()
    
    # Get stats
    total_posts = user_posts.count()
    published_posts = user_posts.filter(published=True).count()
    total_likes = sum(post.likes_count_display for post in user_posts)
    total_comments = sum(post.comments_count_display for post in user_posts)
    
    context = {
        'user_posts': user_posts,
        'total_posts': total_posts,
        'published_posts': published_posts,
        'total_likes': total_likes,
        'total_comments': total_comments,
    }
    
    return render(request, 'blog/user_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    posts = Post.objects.all()
    
    # Add counts to posts
    for post in posts:
        post.likes_count_display = post.likes_count()
        post.comments_count_display = post.comments_count()
    
    # Get stats
    total_posts = posts.count()
    published_posts = posts.filter(published=True).count()
    total_users = User.objects.count()
    total_likes = Like.objects.count()
    total_comments = Comment.objects.count()
    
    context = {
        'posts': posts,
        'total_posts': total_posts,
        'published_posts': published_posts,
        'total_users': total_users,
        'total_likes': total_likes,
        'total_comments': total_comments,
    }
    
    return render(request, 'blog/admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def user_management(request):
    users = User.objects.all().order_by('-date_joined')
    
    # Add profile info to each user
    for user in users:
        try:
            user.profile = UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            user.profile = None
    
    context = {
        'users': users
    }
    
    return render(request, 'blog/user_management.html', context)

@login_required
@user_passes_test(is_admin)
def admin_analytics(request):
    # Get top posts by likes
    top_posts = Post.objects.all()
    for post in top_posts:
        post.likes_count_display = post.likes_count()
    top_posts = sorted(top_posts, key=lambda x: x.likes_count_display, reverse=True)[:10]
    
    # Get recent comments
    recent_comments = Comment.objects.all().order_by('-created_at')[:10]
    
    # Get user registration stats
    user_registrations = {}
    for i in range(6, -1, -1):
        date = timezone.now() - timezone.timedelta(days=i)
        count = User.objects.filter(date_joined__date=date.date()).count()
        user_registrations[date.strftime('%Y-%m-%d')] = count
    
    context = {
        'top_posts': top_posts,
        'recent_comments': recent_comments,
        'user_registrations': user_registrations
    }
    
    return render(request, 'blog/admin_analytics.html', context)

@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'Your post has been created!')
            return redirect('user_dashboard')
    else:
        form = PostForm()
    
    return render(request, 'blog/post_form.html', {'form': form, 'action': 'Create'})

@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    
    # Check if user owns the post or is admin
    if post.author != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit this post.')
        return redirect('user_dashboard')
    
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your post has been updated!')
            
            if request.user.is_staff:
                return redirect('admin_dashboard')
            else:
                return redirect('user_dashboard')
    else:
        form = PostForm(instance=post)
    
    return render(request, 'blog/post_form.html', {'form': form, 'action': 'Edit'})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    
    # Check if user owns the post or is admin
    if post.author != request.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to delete this post.')
        return redirect('user_dashboard')
    
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Your post has been deleted!')
        
        if request.user.is_staff:
            return redirect('admin_dashboard')
        else:
            return redirect('user_dashboard')
    
    return render(request, 'blog/confirm_delete.html', {'post': post})

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
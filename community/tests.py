"""
Tests for Community Forum functionality.
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from .models import ForumSpace, ForumPost, ForumReply, ForumLike, FriendConnection, ForumNotification

User = get_user_model()


class CommunityModelsTestCase(TestCase):
    """Test community models."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            role='patient'
        )
        self.space = ForumSpace.objects.create(
            name='Test Space',
            description='A test space',
            space_type='general',
            icon='💬',
            created_by=self.user
        )
    
    def test_forum_space_creation(self):
        """Test forum space creation."""
        self.assertEqual(self.space.name, 'Test Space')
        self.assertEqual(self.space.space_type, 'general')
        self.assertEqual(self.space.created_by, self.user)
        self.assertTrue(self.space.is_active)
    
    def test_forum_post_creation(self):
        """Test forum post creation."""
        post = ForumPost.objects.create(
            author=self.user,
            space=self.space,
            title='Test Post',
            content='This is a test post',
            visibility='public'
        )
        self.assertEqual(post.title, 'Test Post')
        self.assertEqual(post.author, self.user)
        self.assertEqual(post.space, self.space)
        self.assertEqual(post.visibility, 'public')
        self.assertFalse(post.is_anonymous)
    
    def test_forum_reply_creation(self):
        """Test forum reply creation."""
        post = ForumPost.objects.create(
            author=self.user,
            space=self.space,
            content='Test post',
            visibility='public'
        )
        reply = ForumReply.objects.create(
            post=post,
            author=self.user,
            content='Test reply'
        )
        self.assertEqual(reply.content, 'Test reply')
        self.assertEqual(reply.post, post)
        self.assertEqual(reply.author, self.user)
    
    def test_forum_like_creation(self):
        """Test forum like creation."""
        post = ForumPost.objects.create(
            author=self.user,
            space=self.space,
            content='Test post',
            visibility='public'
        )
        like = ForumLike.objects.create(
            user=self.user,
            post=post
        )
        self.assertEqual(like.user, self.user)
        self.assertEqual(like.post, post)
    
    def test_friend_connection_creation(self):
        """Test friend connection creation."""
        friend = User.objects.create_user(
            username='friend',
            email='friend@example.com',
            password='testpass123',
            role='patient'
        )
        connection = FriendConnection.objects.create(
            user=self.user,
            friend=friend,
            status='pending'
        )
        self.assertEqual(connection.user, self.user)
        self.assertEqual(connection.friend, friend)
        self.assertEqual(connection.status, 'pending')


class CommunityViewsTestCase(TestCase):
    """Test community views."""
    
    def setUp(self):
        """Set up test data."""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            role='patient'
        )
        self.space = ForumSpace.objects.create(
            name='Test Space',
            description='A test space',
            space_type='general',
            icon='💬',
            created_by=self.user
        )
    
    def test_forum_home_view(self):
        """Test forum home view."""
        response = self.client.get(reverse('forum_home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Community Forum')
    
    def test_space_detail_view(self):
        """Test space detail view."""
        response = self.client.get(reverse('space_detail', args=[self.space.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.space.name)
    
    def test_space_create_view_requires_login(self):
        """Test space create view requires login."""
        response = self.client.get(reverse('space_create'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_space_create_view_authenticated(self):
        """Test space create view when authenticated."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('space_create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create New Space')
    
    def test_post_create_view_requires_login(self):
        """Test post create view requires login."""
        response = self.client.get(reverse('post_create', args=[self.space.id]))
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_friends_list_view_requires_login(self):
        """Test friends list view requires login."""
        response = self.client.get(reverse('friends_list'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_notifications_view_requires_login(self):
        """Test notifications view requires login."""
        response = self.client.get(reverse('notifications_list'))
        self.assertEqual(response.status_code, 302)  # Redirect to login


class CommunityPermissionsTestCase(TestCase):
    """Test community permissions."""
    
    def setUp(self):
        """Set up test data."""
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='testpass123',
            role='patient'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='testpass123',
            role='patient'
        )
        self.space = ForumSpace.objects.create(
            name='Test Space',
            description='A test space',
            space_type='general',
            icon='💬',
            created_by=self.user1
        )
        self.post = ForumPost.objects.create(
            author=self.user1,
            space=self.space,
            content='Test post',
            visibility='public'
        )
    
    def test_public_post_visibility(self):
        """Test public post visibility."""
        from .permissions import can_view_post
        self.assertTrue(can_view_post(self.user2, self.post))
    
    def test_private_post_visibility(self):
        """Test private post visibility."""
        from .permissions import can_view_post
        self.post.visibility = 'private'
        self.post.save()
        self.assertFalse(can_view_post(self.user2, self.post))
        self.assertTrue(can_view_post(self.user1, self.post))  # Author can always view
    
    def test_patients_only_post_visibility(self):
        """Test patients-only post visibility."""
        from .permissions import can_view_post
        self.post.visibility = 'patients_only'
        self.post.save()
        self.assertTrue(can_view_post(self.user2, self.post))  # Both are patients
        
        # Test with non-patient user
        admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='testpass123',
            role='admin'
        )
        self.assertTrue(can_view_post(admin_user, self.post))  # Admins can view all


class CommunityNotificationsTestCase(TestCase):
    """Test community notifications."""
    
    def setUp(self):
        """Set up test data."""
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='testpass123',
            role='patient'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='testpass123',
            role='patient'
        )
        self.space = ForumSpace.objects.create(
            name='Test Space',
            description='A test space',
            space_type='general',
            icon='💬',
            created_by=self.user1
        )
        self.post = ForumPost.objects.create(
            author=self.user1,
            space=self.space,
            content='Test post',
            visibility='public'
        )
    
    def test_notification_creation(self):
        """Test notification creation."""
        notification = ForumNotification.objects.create(
            recipient=self.user1,
            sender=self.user2,
            notification_type='new_reply',
            message='User2 replied to your post'
        )
        self.assertEqual(notification.recipient, self.user1)
        self.assertEqual(notification.sender, self.user2)
        self.assertEqual(notification.notification_type, 'new_reply')
        self.assertFalse(notification.is_read)
    
    def test_unread_notification_count(self):
        """Test unread notification count."""
        from .notifications import get_unread_notification_count
        
        # Create some notifications
        ForumNotification.objects.create(
            recipient=self.user1,
            notification_type='new_reply',
            message='Test notification 1'
        )
        ForumNotification.objects.create(
            recipient=self.user1,
            notification_type='new_like',
            message='Test notification 2'
        )
        ForumNotification.objects.create(
            recipient=self.user1,
            notification_type='new_reply',
            message='Test notification 3',
            is_read=True
        )
        
        count = get_unread_notification_count(self.user1)
        self.assertEqual(count, 2)  # Only 2 unread notifications
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Message, Room, Topic, UserProfile

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(ALLOWED_HOSTS=["testserver"], MEDIA_ROOT=TEST_MEDIA_ROOT)
class RoomAndProfileTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(username="student", password="pass12345")

    def test_profile_is_created_for_new_user(self):
        self.assertTrue(UserProfile.objects.filter(user=self.user).exists())

    def test_user_can_upload_profile_picture(self):
        self.client.login(username="student", password="pass12345")
        avatar = SimpleUploadedFile(
            "avatar.png",
            b"small-test-file",
            content_type="image/png",
        )

        response = self.client.post(
            reverse("update-user"),
            {
                "username": "student",
                "email": "student@example.com",
                "first_name": "Study",
                "last_name": "Buddy",
                "bio": "Learning Django",
                "avatar": avatar,
            },
        )

        self.assertRedirects(response, reverse("user-profile", args=[self.user.username]))
        self.user.refresh_from_db()
        self.assertEqual(self.user.profile.bio, "Learning Django")
        self.assertTrue(self.user.profile.avatar.name.startswith("avatars/"))

    def test_user_can_create_room(self):
        self.client.login(username="student", password="pass12345")

        response = self.client.post(
            reverse("create-room"),
            {
                "topic": "Python",
                "name": "Python Study",
                "description": "Daily practice",
            },
        )

        self.assertRedirects(response, reverse("home"))
        room = Room.objects.get(name="Python Study")
        self.assertEqual(room.host, self.user)
        self.assertEqual(room.topic.name, "Python")
        self.assertIn(self.user, room.participants.all())

    def test_logged_in_user_can_post_room_message(self):
        topic = Topic.objects.create(name="Django")
        room = Room.objects.create(host=self.user, topic=topic, name="Django Chat")
        self.client.login(username="student", password="pass12345")

        response = self.client.post(reverse("room", args=[room.id]), {"body": "Hello!"})

        self.assertRedirects(response, reverse("room", args=[room.id]))
        self.assertTrue(Message.objects.filter(room=room, user=self.user, body="Hello!").exists())
        self.assertIn(self.user, room.participants.all())

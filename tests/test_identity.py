from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User

from .base import PASSWORD, World


class Email(World, TestCase):
    def setUp(self):
        self.setup_world()

    def test_manager_and_model_save_normalize(self):
        self.assertEqual(User.objects.create_user("  Mixed@Example.TEST ", PASSWORD).email,
                         "mixed@example.test")
        user = User(email="\tOther.Case@Example.TEST ")
        user.set_password(PASSWORD)
        user.full_clean()
        user.save()
        self.assertEqual(user.email, "other.case@example.test")

    def test_login_in_any_case(self):
        self.assertTrue(authenticate(email=" EDITOR@Example.Test ", password=PASSWORD))
        response = Client().post(reverse("wagtailadmin_login"),
                                 {"username": "EDITOR@EXAMPLE.TEST", "password": PASSWORD})
        self.assertEqual(response.status_code, 302)

    def test_users_ui_creation_is_normalized_and_duplicates_refused(self):
        client = self.client_for(self.admin)
        data = {"email": "  New.Person@Example.TEST ", "first_name": "N", "last_name": "P",
                "password1": PASSWORD, "password2": PASSWORD, "is_active": "on"}
        response = client.post(reverse("wagtailusers_users:add"), data)
        self.assertEqual(response.status_code, 302, response.content.decode()[-3000:])
        self.assertTrue(User.objects.filter(email="new.person@example.test").exists())
        data["email"] = "NEW.PERSON@example.test"
        self.assertEqual(client.post(reverse("wagtailusers_users:add"), data).status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact="new.person@example.test").count(), 1)

    def test_database_constraints_stop_bulk_writes(self):
        cases = [
            lambda: User.objects.filter(pk=self.editor.pk).update(email="Editor@example.test"),
            lambda: User.objects.filter(pk=self.editor.pk).update(email=" editor@example.test"),
            lambda: User.objects.bulk_create([User(email="EDITOR@example.test", password="!")]),
            lambda: User.objects.bulk_create([User(email="author@example.test", password="!")]),
        ]
        for case in cases:
            with self.assertRaises(IntegrityError), transaction.atomic():
                case()

    def test_bigint_primary_key_and_no_username(self):
        self.assertEqual(User._meta.pk.get_internal_type(), "BigAutoField")
        self.assertNotIn("username", [f.name for f in User._meta.fields])

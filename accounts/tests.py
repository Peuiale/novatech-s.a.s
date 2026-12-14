from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

TOKEN_URL = "/api/token/"
REFRESH_URL = "/api/token/refresh/"
PASSWORD = "Sample-Pass-2026!"


class UserModelTests(TestCase):
    def test_create_user_hashes_password(self):
        user = User.objects.create_user(username="sample01", password=PASSWORD)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertTrue(user.check_password(PASSWORD))

    def test_default_role_is_employee(self):
        user = User.objects.create_user(username="sample02", password=PASSWORD)
        self.assertEqual(user.role, User.Role.EMPLOYEE)

    def test_role_is_persisted(self):
        User.objects.create_user(
            username="sample03", password=PASSWORD, role=User.Role.ANALYST
        )
        self.assertEqual(
            User.objects.get(username="sample03").role, User.Role.ANALYST
        )

    def test_admin_role_has_no_django_privileges(self):
        user = User.objects.create_user(
            username="sample04", password=PASSWORD, role=User.Role.ADMIN
        )
        user.refresh_from_db()
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_unknown_role_fails_validation(self):
        user = User(username="sample05", role="OWNER")
        user.set_password(PASSWORD)
        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_role_choices(self):
        self.assertEqual(
            set(User.Role.values), {"EMPLOYEE", "ANALYST", "ADMIN"}
        )


class TokenTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username="sample10", password=PASSWORD)

    def obtain(self, username="sample10", password=PASSWORD, **extra):
        return self.client.post(
            TOKEN_URL,
            {"username": username, "password": password},
            format="json",
            **extra,
        )

    def test_login_returns_access_and_refresh(self):
        response = self.obtain()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertNotIn("password", response.data)

    def test_login_with_wrong_password(self):
        response = self.obtain(password="wrong-value")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_unknown_user(self):
        response = self.obtain(username="missing")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_inactive_user(self):
        self.user.is_active = False
        self.user.save()
        response = self.obtain()
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_missing_fields(self):
        response = self.client.post(TOKEN_URL, {"username": "sample10"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_response_has_no_password_hash(self):
        response = self.obtain()
        self.assertNotIn(self.user.password, response.content.decode())

    def test_refresh_returns_new_access(self):
        tokens = self.obtain().data
        response = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_refresh_with_invalid_token(self):
        response = self.client.post(
            REFRESH_URL, {"refresh": "not-a-valid-token"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_with_tampered_token(self):
        refresh = self.obtain().data["refresh"]
        tampered = refresh[:-4] + ("aaaa" if refresh[-4:] != "aaaa" else "bbbb")
        response = self.client.post(REFRESH_URL, {"refresh": tampered}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_access_token(self):
        access = self.obtain().data["access"]
        response = self.client.post(REFRESH_URL, {"refresh": access}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_endpoint_rejects_get(self):
        response = self.client.get(TOKEN_URL)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_sixth_failed_login_from_same_ip_is_rate_limited(self):
        for _ in range(5):
            response = self.obtain(password="wrong-value")
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.obtain(password="wrong-value")
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertGreater(int(response["Retry-After"]), 0)

    def test_successful_login_resets_failed_attempts(self):
        for _ in range(4):
            self.obtain(password="wrong-value")

        response = self.obtain()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.obtain(password="wrong-value")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_failed_attempts_are_tracked_per_ip(self):
        for _ in range(5):
            self.obtain(password="wrong-value", REMOTE_ADDR="192.0.2.10")

        response = self.obtain(password="wrong-value", REMOTE_ADDR="192.0.2.11")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserManagementTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_user(
            username="admin01", password=PASSWORD, role=User.Role.ADMIN
        )
        self.employee = User.objects.create_user(
            username="employee01", password=PASSWORD, role=User.Role.EMPLOYEE
        )
        self.analyst = User.objects.create_user(
            username="analyst01", password=PASSWORD, role=User.Role.ANALYST
        )

    def login(self, user):
        response = self.client.post(
            TOKEN_URL,
            {"username": user.username, "password": PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_users_api_requires_authentication(self):
        response = self.client.get("/api/usuarios/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_only_admin_can_manage_users(self):
        for user in (self.employee, self.analyst):
            self.login(user)
            response = self.client.get("/api/usuarios/")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            self.client.credentials()

    def test_admin_can_list_users(self):
        self.login(self.admin)
        response = self.client.get("/api/usuarios/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)
        self.assertNotIn("password", response.data[0])

    def test_admin_can_create_user_with_hashed_password_and_role(self):
        self.login(self.admin)
        response = self.client.post(
            "/api/usuarios/",
            {
                "username": "new-analyst",
                "email": "new-analyst@example.test",
                "role": User.Role.ANALYST,
                "password": "New-Analyst-Password!2026",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="new-analyst")
        self.assertTrue(user.check_password("New-Analyst-Password!2026"))
        self.assertEqual(user.role, User.Role.ANALYST)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_admin_can_modify_user_without_exposing_password(self):
        self.login(self.admin)
        response = self.client.patch(
            f"/api/usuarios/{self.employee.id}/",
            {"role": User.Role.ANALYST, "password": "Updated-Password!2026"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("password", response.data)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.role, User.Role.ANALYST)
        self.assertTrue(self.employee.check_password("Updated-Password!2026"))

    def test_admin_cannot_delete_users(self):
        self.login(self.admin)
        response = self.client.delete(f"/api/usuarios/{self.employee.id}/")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(User.objects.filter(pk=self.employee.pk).exists())

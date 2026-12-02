from rest_framework.test import APIClient, APITestCase
from .models import User

class AuthenticationApiTests(APITestCase):
    def test_registration_always_creates_customer_and_returns_tokens(self):
        response = self.client.post("/api/v1/auth/register/", {"username": "newcustomer", "email": "food@example.test", "password": "SafePass!2026", "role": "admin"}, format="json")
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="food@example.test")
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_by_email_and_logout_blacklists_refresh_token(self):
        User.objects.create_user(username="sam", email="sam@example.test", password="SafePass!2026")
        login = self.client.post("/api/v1/auth/login/", {"email": "SAM@example.test", "password": "SafePass!2026"}, format="json")
        self.assertEqual(login.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        self.assertEqual(self.client.get("/api/v1/auth/me/").data["role"], "customer")
        logout = self.client.post("/api/v1/auth/logout/", {"refresh": login.data["refresh"]}, format="json")
        self.assertEqual(logout.status_code, 205)
        refresh = self.client.post("/api/v1/auth/token/refresh/", {"refresh": login.data["refresh"]}, format="json")
        self.assertEqual(refresh.status_code, 401)

    def test_customer_cannot_blacklist_another_accounts_refresh_token(self):
        first=User.objects.create_user(username="first",email="first@example.test",password="SafePass!2026")
        second=User.objects.create_user(username="second",email="second@example.test",password="SafePass!2026")
        from rest_framework_simplejwt.tokens import RefreshToken
        foreign=str(RefreshToken.for_user(second))
        self.client.force_authenticate(first)
        self.assertEqual(self.client.post("/api/v1/auth/logout/",{"refresh":foreign},format="json").status_code,403)

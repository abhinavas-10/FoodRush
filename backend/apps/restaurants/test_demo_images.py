from django.test import SimpleTestCase, override_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from apps.restaurants.management.demo_images import may_replace, asset_url

class DemoImagePolicyTests(SimpleTestCase):
    @override_settings(DEBUG=False)
    def test_backfill_refuses_non_development_settings_before_database_access(self):
        with self.assertRaises(CommandError):
            call_command('backfill_demo_images', confirm_disposable=True)

    def test_custom_upload_is_preserved(self):
        self.assertFalse(may_replace('https://res.cloudinary.com/owner/upload/food.jpg', '/images/demo/main.svg'))

    def test_only_missing_or_exact_seed_reference_is_replaced(self):
        self.assertTrue(may_replace('', '/images/demo/main.svg'))
        self.assertTrue(may_replace('/images/demo/main.svg', '/images/demo/main.svg'))
        self.assertFalse(may_replace('/images/custom/main.svg', '/images/demo/main.svg'))

    def test_repeated_backfill_preserves_result(self):
        self.assertFalse(may_replace(asset_url('butter-chicken'), '/images/demo/main.svg'))

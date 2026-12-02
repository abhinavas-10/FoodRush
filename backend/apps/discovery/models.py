from django.db import models

class SearchActivity(models.Model):
    query = models.CharField(max_length=180, db_index=True)
    normalized_query = models.CharField(max_length=180, db_index=True)
    user = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="search_activity")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        indexes = [models.Index(fields=["normalized_query", "-created_at"])]

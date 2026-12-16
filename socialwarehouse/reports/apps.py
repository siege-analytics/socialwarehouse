from django.apps import AppConfig


class ReportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "socialwarehouse.reports"
    label = "sw_reports"
    verbose_name = "SocialWarehouse Reports"

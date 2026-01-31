from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class GeneratorConfig(AppConfig):
    name = "at_web_test_generator.apps.generator"
    label = "generator"
    verbose_name = _("generator")

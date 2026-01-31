from django.db import models
from django.utils.translation import gettext_lazy as _

# Create your models here.


class Test(models.Model):
    class Modes(models.IntegerChoices):
        ONE_ATTEMPT = 1, _("one_attempt")
        CAN_RETURN = 2, _("can_return")
        FULL_PAGE = 3, _("full_page")

    name = models.CharField(max_length=255, verbose_name=_("name"))

    variants_count = models.IntegerField(verbose_name=_("variants_count"))
    questions_per_variant = models.IntegerField(verbose_name=_("questions_per_variant"))
    minutes_to_answer = models.IntegerField(verbose_name=_("minutes_to_answer"))
    mode = models.IntegerField(verbose_name=_("mode"), choices=Modes.choices, default=Modes.FULL_PAGE)
    ontology_name = models.CharField(max_length=255, verbose_name=_("ontology_name"))

    created = models.DateTimeField(auto_now_add=True, verbose_name=_("created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("updated"))

    class Meta:
        verbose_name = _("test")
        verbose_name_plural = _("tests")

    def __str__(self):
        return self.name


class Variant(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="variants", verbose_name=_("test"))
    is_active = models.BooleanField(default=True, verbose_name=_("is_active"))

    created = models.DateTimeField(auto_now_add=True, verbose_name=_("created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("updated"))

    class Meta:
        verbose_name = _("variant")
        verbose_name_plural = _("variants")

    def __str__(self):
        return self.test.name


class UsedOntologyFragment(models.Model):
    test = models.ForeignKey(
        Test, on_delete=models.CASCADE, related_name="used_ontology_fragments", verbose_name=_("test")
    )
    ontology_name = models.CharField(max_length=255, verbose_name=_("ontology_name"))

    created = models.DateTimeField(auto_now_add=True, verbose_name=_("created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("updated"))

    class Meta:
        verbose_name = _("used_ontology_fragment")
        verbose_name_plural = _("used_ontology_fragments")


class UsedVertex(models.Model):
    fragment = models.ForeignKey(
        UsedOntologyFragment, on_delete=models.CASCADE, related_name="vertices", verbose_name=_("fragment")
    )
    vertex_name = models.CharField(max_length=255, verbose_name=_("vertex_name"))

    created = models.DateTimeField(auto_now_add=True, verbose_name=_("created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("updated"))

    class Meta:
        verbose_name = _("used_vertex")
        verbose_name_plural = _("used_vertices")


class Question(models.Model):
    variant = models.ForeignKey(Variant, on_delete=models.CASCADE, related_name="questions", verbose_name=_("variant"))
    text = models.TextField(verbose_name=_("text"))
    ontology_vertex_name = models.CharField(max_length=255, verbose_name=_("ontology_vertex_name"))
    difficulty = models.IntegerField(verbose_name=_("difficulty"))
    from_vertex = models.ForeignKey(
        UsedVertex, on_delete=models.CASCADE, related_name="questions", verbose_name=_("used_vertex")
    )

    created = models.DateTimeField(auto_now_add=True, verbose_name=_("created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("updated"))

    class Meta:
        verbose_name = _("question")
        verbose_name_plural = _("questions")

    def __str__(self):
        return self.text


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers", verbose_name=_("question"))
    text = models.TextField(verbose_name=_("text"))
    is_correct = models.BooleanField(default=False, verbose_name=_("is_correct"))

    created = models.DateTimeField(auto_now_add=True, verbose_name=_("created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("updated"))

    class Meta:
        verbose_name = _("answer")
        verbose_name_plural = _("answers")

    def __str__(self):
        return self.text

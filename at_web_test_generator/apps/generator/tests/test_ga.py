import time
from pathlib import Path

from at_ontology.apps.ontology import models as ontology_models
from at_ontology.apps.ontology.management.commands import load_from_legacy_db
from at_ontology.apps.ontology.service import OntologyService
from at_ontology.apps.ontology_model import models as ontology_model_models
from at_ontology.apps.ontology_model.import_loader import DBLoader
from at_ontology.apps.ontology_model.management.commands import load_ontology_model
from at_ontology_parser.parsing.parser import Parser
from django.db.models import Q
from django.test import TestCase

from at_web_test_generator.apps.generator.evolution_loop import GAEvolver
from at_web_test_generator.apps.generator.evolution_loop import QuestionShaker
from at_web_test_generator.apps.generator.index_builder import GAQuestionIndexBuilder
from at_web_test_generator.apps.generator.service import GeneratorService

# Create your tests here.

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

NORMATIVE_TYPES = FIXTURES_DIR / "normative-types" / "types.mdl.yaml"
APPLIED_TYPES = FIXTURES_DIR / "applied-types" / "types.mdl.yaml"
LEGACY_DB = FIXTURES_DIR / "legacy_db" / "development.sqlite3"


# at_web_test_generator.apps.generator.tests.test_ga
class TestGA(TestCase):
    databases = ["default", "ontology"]

    def setup_ontologies(self):
        if not ontology_model_models.OntologyModel.objects.filter(name="normative-types").exists():
            load_ontology_model.Command().handle(file=NORMATIVE_TYPES)

        if not ontology_model_models.OntologyModel.objects.filter(name="applied-types").exists():
            load_ontology_model.Command().handle(file=APPLIED_TYPES)

        if not ontology_models.Ontology.objects.filter(name="Введение в интеллектуальные системы").exists():
            load_from_legacy_db.Command().handle(db=LEGACY_DB)

    def setUp(self):
        self.setup_ontologies()

        return super().setUp()

    def test_ga(self):
        ontology_db = ontology_models.Ontology.objects.get(name="Введение в интеллектуальные системы")

        vertex_type = ontology_model_models.VertexType.objects.get(name="CourceDiscipline.vertex_types.CourseElement")
        hierarchy_type = ontology_model_models.RelationshipType.objects.get(
            name="CourceDiscipline.relationship_types.Hierarchy"
        )

        vertices = ontology_db.vertices.filter(type=vertex_type)

        vertex_ids = [str(vt.id) for vt in vertices]

        print("Getting ontology source")

        start = time.perf_counter()

        ontology_source = OntologyService.ontology_source_from_db(
            ontology_db,
            vertex_query=Q(type=vertex_type),
            relationship_query=Q(type=hierarchy_type),
        )

        end = time.perf_counter()

        print(f"Loaded in {end - start:.2f} seconds")

        start = time.perf_counter()

        print("Parsing ontology")

        parser = Parser()
        parser.import_loaders.append(DBLoader())
        ontology = parser.load_ontology_data(ontology_source, orig_name="<ontology>", full_path="ontology")
        parser.finalize_references()

        end = time.perf_counter()

        print(f"Parsed in {end - start:.2f} seconds")

        graph = GeneratorService.build_course_graph(ontology, fragment=vertex_ids)

        indexer = GAQuestionIndexBuilder.build(graph=graph)

        shaker = QuestionShaker(indexer)

        vertices_with_questions = list(shaker.questions_by_vertex.keys())

        start = time.perf_counter()
        print("Genetic algorithm started")

        generations = 300

        evolver = GAEvolver(
            shaker=shaker,
            vertex_ids=vertices_with_questions,
            questions_per_variant=15,
            population_size=25,
            generations=generations,
        )
        veriants = evolver.run()

        end = time.perf_counter()
        print(f"GA finished in {end - start:.2f} seconds for {generations} generations")

        self.assertEqual(len(veriants), 25)

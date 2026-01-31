import random

from at_web_test_generator.apps.generator.crossover import GACrossover
from at_web_test_generator.apps.generator.dto import GAVariant
from at_web_test_generator.apps.generator.fitness_evaluator import FitnessEvaluator
from at_web_test_generator.apps.generator.selection import GASelector
from at_web_test_generator.apps.generator.service import GeneratorService
from at_web_test_generator.apps.generator.shaker import QuestionShaker


class GAEvolver:
    def __init__(
        self,
        shaker: QuestionShaker,
        vertex_ids: list[str],
        questions_per_variant: int,
        population_size: int = 20,
        generations: int = 50,
        mutation_chance: float = 0.5,
        strong_mutation: bool = True,
        fitness_evaluator: FitnessEvaluator = None,
        selector: GASelector = None,
        seed: int | None = None,
    ):
        self.shaker = shaker
        self.vertex_ids = vertex_ids
        self.questions_per_variant = questions_per_variant
        self.population_size = population_size
        self.generations = generations
        self.mutation_chance = mutation_chance
        self.strong_mutation = strong_mutation

        self.fitness = fitness_evaluator or FitnessEvaluator(all_vertex_ids=vertex_ids)
        self.selector = selector or GASelector(fitness=self.fitness)
        self.history = []

        if seed is not None:
            random.seed(seed)

    def _initialize_population(self) -> list[GAVariant]:
        population: list[GAVariant] = []
        for _ in range(self.population_size):
            variant = GeneratorService.generate_variant(
                self.shaker,
                self.vertex_ids,
                self.questions_per_variant,
                used_questions=[qn for p in population for qn in p.questions],
            )
            population.append(variant)
        return population

    def _evolve_generation(self, population: list[GAVariant]) -> list[GAVariant]:
        # --- 1. selection ---
        selected = self.selector.select(population, target_size=self.population_size)

        self.history.append(self._copy(population))

        # --- 2. crossover ---
        offspring = []
        offspring = []
        offspring_needed = self.population_size - len(selected)

        for i in range(0, len(selected) - 1, 2):
            a, b = selected[i], selected[i + 1]
            child = GACrossover.crossover(a, b, shaker=self.shaker, vertex_ids=self.vertex_ids)
            offspring.append(child)

        while len(offspring) < offspring_needed:
            a = random.choice(selected)
            b = random.choice(selected)

            child = GACrossover.crossover(a, b, shaker=self.shaker, vertex_ids=self.vertex_ids)

            offspring.append(child)

        # --- 3. mutation ---
        for v in offspring:
            used_questions = [qn for p in population for qn in p.questions]
            GeneratorService.mutate_variant(v, self.shaker, self.vertex_ids, self.mutation_chance, used_questions)
            if self.strong_mutation:
                if random.random() < 0.5:
                    used_questions = [qn for p in population for qn in p.questions]
                    GeneratorService.strong_mutation_variant(v, self.shaker, self.vertex_ids, used_questions)

        # --- 4. new population ---
        population = selected + offspring
        population = population[: self.population_size]  # safety trim

        for v in population:
            v._fitness = None

        return population

    def run(self) -> list[GAVariant]:
        self.history = []

        population = self._initialize_population()

        for _ in range(1, self.generations + 1):
            population = self._evolve_generation(population)

        for v in population:
            v._fitness = self.fitness.evaluate_variant(v)

        self.history.append(self._copy(population))

        return population

    def _copy(self, population: list[GAVariant]) -> list[GAVariant]:
        return [v._copy() for v in population]

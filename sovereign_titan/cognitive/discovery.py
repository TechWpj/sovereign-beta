from __future__ import annotations

import ast
import random
from typing import Any, Callable, Dict, List, Optional

from sovereign_titan.utils import INTERNAL_LOG

from sovereign_titan.cognitive.sandbox import Sandbox


class DiscoveryEngine:
    """
    Discovery Engine - Genetic algorithm for code evolution.

    Features:
    - AST-based genetic crossover
    - Mutation operations
    - Fitness evaluation
    - Population management
    """

    def __init__(self, config: Dict[str, Any], sandbox: Sandbox):
        self.config = config
        self.sandbox = sandbox

        self.population_size = config.get("population_size", 16)
        self.generations = config.get("generations", 10)
        self.mutation_rate = config.get("mutation_rate", 0.15)
        self.crossover_rate = config.get("crossover_rate", 0.7)
        self.elitism = config.get("elitism", 2)

        # Current population
        self.population: List[Dict[str, Any]] = []
        self.generation = 0
        self.best_fitness = 0.0

        INTERNAL_LOG.info("DiscoveryEngine", "Initialized", {
            "population_size": self.population_size,
            "mutation_rate": self.mutation_rate
        })

    def initialize_population(self, seed_code: str,
                            fitness_fn: Callable[[str], float]) -> None:
        """Initialize population from seed code."""
        self.population = []
        self.generation = 0

        # Add seed as first individual
        self.population.append({
            "code": seed_code,
            "fitness": fitness_fn(seed_code),
            "generation": 0
        })

        # Generate variants through mutation
        while len(self.population) < self.population_size:
            variant = self._mutate(seed_code)
            fitness = fitness_fn(variant)
            self.population.append({
                "code": variant,
                "fitness": fitness,
                "generation": 0
            })

        self._sort_population()
        self.best_fitness = self.population[0]["fitness"]

    def evolve(self, fitness_fn: Callable[[str], float]) -> Dict[str, Any]:
        """Run one generation of evolution."""
        if not self.population:
            return {"error": "Population not initialized"}

        self.generation += 1
        new_population = []

        # Elitism - keep best individuals
        for i in range(self.elitism):
            if i < len(self.population):
                elite = self.population[i].copy()
                elite["generation"] = self.generation
                new_population.append(elite)

        # Generate new individuals
        while len(new_population) < self.population_size:
            # Selection (tournament)
            parent1 = self._tournament_select()
            parent2 = self._tournament_select()

            # Crossover
            if random.random() < self.crossover_rate:
                child_code = self._crossover(parent1["code"], parent2["code"])
            else:
                child_code = parent1["code"]

            # Mutation
            if random.random() < self.mutation_rate:
                child_code = self._mutate(child_code)

            # Evaluate fitness
            fitness = fitness_fn(child_code)
            new_population.append({
                "code": child_code,
                "fitness": fitness,
                "generation": self.generation
            })

        self.population = new_population
        self._sort_population()
        self.best_fitness = self.population[0]["fitness"]

        return {
            "generation": self.generation,
            "best_fitness": self.best_fitness,
            "avg_fitness": sum(p["fitness"] for p in self.population) / len(self.population),
            "population_size": len(self.population)
        }

    def _tournament_select(self, tournament_size: int = 3) -> Dict[str, Any]:
        """Tournament selection."""
        contestants = random.sample(self.population, min(tournament_size, len(self.population)))
        return max(contestants, key=lambda x: x["fitness"])

    def _crossover(self, code1: str, code2: str) -> str:
        """AST-based crossover between two code strings."""
        try:
            tree1 = ast.parse(code1)
            tree2 = ast.parse(code2)

            # Get function bodies
            funcs1 = [n for n in ast.walk(tree1) if isinstance(n, ast.FunctionDef)]
            funcs2 = [n for n in ast.walk(tree2) if isinstance(n, ast.FunctionDef)]

            if funcs1 and funcs2:
                # Swap a random function body
                f1 = random.choice(funcs1)
                f2 = random.choice(funcs2)

                # Simple: take body from f2
                f1.body = f2.body

                return ast.unparse(tree1)

        except Exception as e:
            INTERNAL_LOG.trace("DiscoveryEngine", f"Crossover failed: {e}")

        # Fallback: return one parent
        return code1 if random.random() < 0.5 else code2

    def _mutate(self, code: str) -> str:
        """Apply mutation to code."""
        try:
            tree = ast.parse(code)

            # Random mutation type
            mutation_type = random.choice([
                "swap_operators",
                "change_constant",
                "swap_statements"
            ])

            if mutation_type == "swap_operators":
                tree = self._mutate_operators(tree)
            elif mutation_type == "change_constant":
                tree = self._mutate_constants(tree)
            elif mutation_type == "swap_statements":
                tree = self._mutate_statements(tree)

            return ast.unparse(tree)

        except Exception as e:
            INTERNAL_LOG.trace("DiscoveryEngine", f"Mutation failed: {e}")
            return code

    def _mutate_operators(self, tree: ast.AST) -> ast.AST:
        """Mutate operators in AST."""
        class OpMutator(ast.NodeTransformer):
            def visit_BinOp(self, node):
                if random.random() < 0.3:
                    ops = [ast.Add(), ast.Sub(), ast.Mult(), ast.Div()]
                    node.op = random.choice(ops)
                return self.generic_visit(node)

        return OpMutator().visit(tree)

    def _mutate_constants(self, tree: ast.AST) -> ast.AST:
        """Mutate constants in AST."""
        class ConstMutator(ast.NodeTransformer):
            def visit_Constant(self, node):
                if isinstance(node.value, (int, float)) and random.random() < 0.3:
                    # Small perturbation
                    node.value = node.value * random.uniform(0.8, 1.2)
                    if isinstance(node.value, float) and node.value == int(node.value):
                        node.value = int(node.value)
                return node

        return ConstMutator().visit(tree)

    def _mutate_statements(self, tree: ast.AST) -> ast.AST:
        """Swap statements in AST."""
        for node in ast.walk(tree):
            if hasattr(node, 'body') and isinstance(node.body, list) and len(node.body) > 1:
                if random.random() < 0.3:
                    i, j = random.sample(range(len(node.body)), 2)
                    node.body[i], node.body[j] = node.body[j], node.body[i]
                    break
        return tree

    def _sort_population(self) -> None:
        """Sort population by fitness (descending)."""
        self.population.sort(key=lambda x: x["fitness"], reverse=True)

    def get_best(self) -> Optional[Dict[str, Any]]:
        """Get best individual."""
        if self.population:
            return self.population[0]
        return None

    def get_stats(self) -> Dict[str, Any]:
        """Get discovery engine statistics."""
        return {
            "generation": self.generation,
            "population_size": len(self.population),
            "best_fitness": self.best_fitness,
            "config": {
                "mutation_rate": self.mutation_rate,
                "crossover_rate": self.crossover_rate,
                "elitism": self.elitism
            }
        }

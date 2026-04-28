import json
from collections import deque
from pathlib import Path


class BuildingMap:
    """Stores the building layout and validates grid data."""

    OBSTACLE = "#"
    FREE = "."
    START = "S"
    EXIT = "E"
    PATH = "*"
    AGENT = "A"

    def __init__(self, grid):
        self.grid = [list(row) for row in grid]
        self.rows = len(self.grid)
        self.cols = len(self.grid[0]) if self.rows > 0 else 0
        self.start = None
        self.exits = []
        self.validate()
        self._locate_special_cells()

    def validate(self):
        if not self.grid:
            raise ValueError("Grid cannot be empty.")

        expected_width = len(self.grid[0])
        if expected_width == 0:
            raise ValueError("Grid rows cannot be empty.")

        valid_symbols = {self.OBSTACLE, self.FREE, self.START, self.EXIT}
        start_count = 0
        exit_count = 0

        for row in self.grid:
            if len(row) != expected_width:
                raise ValueError("All grid rows must have the same length.")
            for cell in row:
                if cell not in valid_symbols:
                    raise ValueError(f"Invalid grid symbol: {cell}")
                if cell == self.START:
                    start_count += 1
                elif cell == self.EXIT:
                    exit_count += 1

        if start_count != 1:
            raise ValueError("Grid must contain exactly one start position 'S'.")
        if exit_count < 1:
            raise ValueError("Grid must contain at least one exit 'E'.")

    def _locate_special_cells(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c] == self.START:
                    self.start = (r, c)
                elif self.grid[r][c] == self.EXIT:
                    self.exits.append((r, c))

    def in_bounds(self, position):
        row, col = position
        return 0 <= row < self.rows and 0 <= col < self.cols

    def is_walkable(self, position):
        row, col = position
        return self.grid[row][col] != self.OBSTACLE

    def get_neighbors(self, position):
        row, col = position
        candidates = [
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ]
        return [
            neighbor
            for neighbor in candidates
            if self.in_bounds(neighbor) and self.is_walkable(neighbor)
        ]

    def display(self):
        for row in self.grid:
            print(" ".join(row))

    def display_with_path(self, path):
        path_grid = [row[:] for row in self.grid]
        for row, col in path:
            if path_grid[row][col] == self.FREE:
                path_grid[row][col] = self.PATH

        for row in path_grid:
            print(" ".join(row))

    def display_with_agent(self, agent_position, path=None):
        temp_grid = [row[:] for row in self.grid]
        if path:
            for row, col in path:
                if temp_grid[row][col] == self.FREE:
                    temp_grid[row][col] = self.PATH

        row, col = agent_position
        if temp_grid[row][col] in {self.FREE, self.PATH}:
            temp_grid[row][col] = self.AGENT

        for row in temp_grid:
            print(" ".join(row))


class Agent:
    """Represents a goal-based agent that plans and follows a route."""

    def __init__(self, start_position, goal_positions):
        self.current_position = start_position
        self.goal_positions = set(goal_positions)
        self.planned_path = []

    def is_already_safe(self):
        return self.current_position in self.goal_positions

    def plan_route(self, pathfinder):
        self.planned_path = pathfinder.find_shortest_path(
            self.current_position,
            self.goal_positions,
        )
        return self.planned_path

    def follow_path(self):
        if not self.planned_path:
            return []

        movement_steps = []
        for position in self.planned_path[1:]:
            self.current_position = position
            movement_steps.append(position)
        return movement_steps


class PathFinder:
    """Uses Breadth-First Search to find the shortest path to an exit."""

    def __init__(self, building_map):
        self.building_map = building_map

    def find_shortest_path(self, start, exits):
        if start in exits:
            return [start]

        queue = deque([start])
        visited = {start}
        parent = {start: None}

        while queue:
            current = queue.popleft()

            if current in exits:
                return self._reconstruct_path(parent, current)

            for neighbor in self.building_map.get_neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    parent[neighbor] = current
                    queue.append(neighbor)

        return None

    @staticmethod
    def _reconstruct_path(parent, goal):
        path = []
        current = goal

        while current is not None:
            path.append(current)
            current = parent[current]

        path.reverse()
        return path


DEFAULT_SCENARIOS = [
    {
        "title": "Scenario 1: Large building navigation",
        "grid": [
            "S...#....#..",
            ".##.#.##.#..",
            "....#....#..",
            ".####.##.#.#",
            "....#....#E.",
            ".##.#.####..",
            "....#....#..",
            ".####.##.#..",
            "...E.....#..",
        ],
    },
    {
        "title": "Scenario 2: Fully blocked grid",
        "grid": [
            "S##",
            "###",
            "##E",
        ],
    },
    {
        "title": "Scenario 3: Multiple exits, choose nearest",
        "grid": [
            "S........E",
            ".######...",
            ".E........",
            ".######...",
            "..........",
        ],
    },
]


def explain_steps(path):
    if not path:
        print("Steps taken: 0")
        return

    print(f"Steps taken: {len(path) - 1}")
    print("Path coordinates:")
    for step_number, position in enumerate(path):
        print(f"  Step {step_number}: {position}")


def show_path_progression(building, path):
    if not path:
        return

    print("\nStep-by-step movement:")
    for step_number, position in enumerate(path):
        print(f"\nState at step {step_number}:")
        building.display_with_agent(position, path[: step_number + 1])


def run_simulation(grid, title):
    print(f"\n{title}")
    print("-" * len(title))

    try:
        building = BuildingMap(grid)
        agent = Agent(building.start, building.exits)
        pathfinder = PathFinder(building)

        print("Original grid:")
        building.display()

        if agent.is_already_safe():
            path = [agent.current_position]
            print("\nStart position is already at an exit.")
            print("Final grid:")
            building.display_with_path(path)
            explain_steps(path)
            show_path_progression(building, path)
            return

        path = agent.plan_route(pathfinder)

        if path is None:
            print("\nNo possible path to any exit.")
            return

        agent.follow_path()

        print("\nGrid with shortest path:")
        building.display_with_path(path)
        explain_steps(path)
        show_path_progression(building, path)

    except ValueError as error:
        print(f"Input error: {error}")


def load_scenarios_from_json(file_path="grid.json"):
    path = Path(file_path)
    if not path.exists():
        return DEFAULT_SCENARIOS

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict) and "grid" in data:
        title = data.get("title", "Scenario from JSON")
        return [{"title": title, "grid": data["grid"]}]

    if isinstance(data, dict) and "scenarios" in data:
        return data["scenarios"]

    raise ValueError("grid.json must contain either 'grid' or 'scenarios'.")


def main():
    scenarios = load_scenarios_from_json()
    for scenario in scenarios:
        run_simulation(scenario["grid"], scenario["title"])


if __name__ == "__main__":
    main()

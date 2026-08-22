# agent.py
import random
from collections import deque
import heapq


def get_neighbors(pos, walls, grid_size):
    """Return (action, next_pos) pairs for all legal, non-wall moves from pos."""
    x, y = pos
    width, height = grid_size
    moves = [("Up", (0, 1)), ("Down", (0, -1)), ("Left", (-1, 0)), ("Right", (1, 0))]
    neighbors = []
    for action, (dx, dy) in moves:
        nx, ny = x + dx, y + dy
        if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in walls:
            neighbors.append((action, (nx, ny)))
    return neighbors


def bfs_search(start, food_positions, walls, grid_size):
    """Breadth-First Search: FIFO queue, explores shallowest nodes first."""
    frontier = deque([(start, [])])
    reached = {start}

    while frontier:
        pos, path = frontier.popleft()
        if pos in food_positions:
            return path
        for action, next_pos in get_neighbors(pos, walls, grid_size):
            if next_pos not in reached:
                reached.add(next_pos)
                frontier.append((next_pos, path + [action]))

    return []


def dfs_search(start, food_positions, walls, grid_size):
    """Depth-First Search: LIFO stack, explores deepest nodes first."""
    frontier = [(start, [])]
    reached = {start}

    while frontier:
        pos, path = frontier.pop()
        if pos in food_positions:
            return path
        for action, next_pos in get_neighbors(pos, walls, grid_size):
            if next_pos not in reached:
                reached.add(next_pos)
                frontier.append((next_pos, path + [action]))

    return []


def ucs_search(start, food_positions, walls, grid_size):
    """Uniform-Cost Search: priority queue ordered by path cost g(n)."""
    counter = 0  # tie-breaker so heapq never compares position tuples
    frontier = [(0, counter, start, [])]
    best_cost = {start: 0}

    while frontier:
        cost, _, pos, path = heapq.heappop(frontier)

        if cost > best_cost.get(pos, float('inf')):
            continue  # stale entry, a cheaper path to pos was already reached

        if pos in food_positions:
            return path

        for action, next_pos in get_neighbors(pos, walls, grid_size):
            new_cost = cost + 1  # every move costs 1
            if new_cost < best_cost.get(next_pos, float('inf')):
                best_cost[next_pos] = new_cost
                counter += 1
                heapq.heappush(frontier, (new_cost, counter, next_pos, path + [action]))

    return []


class SearchAgent:
    """A search-driven agent that plans a full path to the nearest food and executes it step-by-step."""

    SEARCH_FUNCS = {
        'BFS': bfs_search,
        'DFS': dfs_search,
        'UCS': ucs_search,
    }

    def __init__(self):
        self.actions_pool = ['Up', 'Down', 'Left', 'Right']
        self.plan = []
        self.active_algo = 'BFS'

    def sense_and_act(self, percept: dict) -> str:
        pos = percept['position']
        food_positions = set(percept['all_food'])
        walls = set(percept['walls'])
        grid_size = percept['grid_size']

        if not food_positions:
            return random.choice(self.actions_pool)

        if not self.plan:
            search_func = self.SEARCH_FUNCS[self.active_algo]
            self.plan = search_func(pos, food_positions, walls, grid_size)

        if not self.plan:
            safe_moves = [a for a, _ in get_neighbors(pos, walls, grid_size)]
            return random.choice(safe_moves) if safe_moves else random.choice(self.actions_pool)

        return self.plan.pop(0)
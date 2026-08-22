# visual_grid_game.py
import random
import tkinter as tk


class VisualGridHuntGame:
    """A flexible Pacman-style grid environment with support for configurable opponents and larger scales."""

    def __init__(self, width=10, height=10, num_food=10, num_opponents=2, custom_walls=None):
        self.width = width
        self.height = height
        self.agent_pos = [0, 0]  # Starting position (x, y)

        if custom_walls is not None:
            self.walls = set(custom_walls)
        else:
            # Generate some default scattered walls for a larger grid
            self.walls = {(2, 2), (2, 3), (5, 5), (6, 5), (3, 7)}

        # Dynamically generate random food positions avoiding walls and agent start
        self.food_positions = set()
        while len(self.food_positions) < num_food:
            fx = random.randint(0, self.width - 1)
            fy = random.randint(0, self.height - 1)
            pos_tuple = (fx, fy)
            if pos_tuple != (0, 0) and pos_tuple not in self.walls:
                self.food_positions.add(pos_tuple)

        # Generate adversarial opponents
        self.opponents = []
        while len(self.opponents) < num_opponents:
            ox = random.randint(0, self.width - 1)
            oy = random.randint(0, self.height - 1)
            op_pos = [ox, oy]
            if tuple(op_pos) != (0, 0) and tuple(op_pos) not in self.walls and tuple(op_pos) not in self.food_positions:
                self.opponents.append(op_pos)

        # Generate toxic traps
        self.toxic_traps = set()
        while len(self.toxic_traps) < 5:  # CHANGED: was 4
            tx = random.randint(0, self.width - 1)
            ty = random.randint(0, self.height - 1)
            trap = (tx, ty)

            if (
                    trap != (0, 0)
                    and trap not in self.walls
                    and trap not in self.food_positions
                    and list(trap) not in self.opponents  # CHANGED: added opponent check
            ):
                self.toxic_traps.add(trap)

        self.score = 0
        self.steps = 0
        self.collision = False

    # CHANGED: get_percept() rewritten below — replaces the old version that
    # returned agent_pos/opponent_positions/hit_wall/collision/score/remaining_food.
    def get_percept(self) -> dict:  # CHANGED

        x, y = self.agent_pos  # NEW

        # Agent can only sense the cell directly in front (UP direction)  # NEW
        next_cell = (x, y + 1)  # NEW

        wall_ahead = (  # NEW
            next_cell in self.walls  # NEW
            or next_cell[1] >= self.height  # NEW
        )  # NEW

        return {  # CHANGED: entire return dict restructured
            "position": (x, y),  # NEW
            "food_positions": list(self.food_positions),  # NEW
            "wall_positions": list(self.walls),  # NEW
            "food_here": (x, y) in self.food_positions,  # NEW
            "toxin_here": (x, y) in self.toxic_traps,  # NEW
            "wall_ahead": wall_ahead,  # NEW
            "grid_size": (self.width, self.height)  # NEW
        }

    def execute_action(self, action: str):
        self.steps += 1
        new_pos = list(self.agent_pos)

        if action == 'Up':
            new_pos[1] = min(self.height - 1, new_pos[1] + 1)
        elif action == 'Down':
            new_pos[1] = max(0, new_pos[1] - 1)
        elif action == 'Left':
            new_pos[0] = max(0, new_pos[0] - 1)
        elif action == 'Right':
            new_pos[0] = min(self.width - 1, new_pos[0] + 1)

        if tuple(new_pos) in self.walls:
            self.score -= 5
        else:
            self.agent_pos = new_pos

        tuple_pos = tuple(self.agent_pos)
        if tuple_pos in self.food_positions:
            self.food_positions.remove(tuple_pos)
            self.score += 20

        if tuple_pos in self.toxic_traps:
            self.score -= 15

        for op in self.opponents:
            move = random.choice(['Up', 'Down', 'Left', 'Right', 'Stay'])
            if move == 'Up' and op[1] < self.height - 1:
                op[1] += 1
            elif move == 'Down' and op[1] > 0:
                op[1] -= 1
            elif move == 'Left' and op[0] > 0:
                op[0] -= 1
            elif move == 'Right' and op[0] < self.width - 1:
                op[0] += 1

            if op == self.agent_pos:
                self.score -= 50
                self.collision = True

    def is_done(self) -> bool:
        return len(self.food_positions) == 0 or self.steps >= 60 or self.collision


# NEW: entire SimpleReflexAgent class added
class SimpleReflexAgent:  # NEW

    def sense_and_act(self, percept):  # NEW

        if percept["food_here"]:  # NEW
            return "Up"  # NEW

        elif percept["wall_ahead"]:  # NEW
            return "Left"  # NEW

        else:  # NEW
            return "Up"  # NEW


# NEW: entire ModelBasedAgent class added
class ModelBasedAgent:  # NEW

    def __init__(self):  # NEW
        self.plan = []  # NEW
        self.target = None  # NEW

    def sense_and_act(self, percept):  # NEW
        x, y = percept["position"]  # NEW
        food = percept["food_positions"]  # NEW
        walls = set(percept["wall_positions"])  # NEW
        grid_size = percept.get("grid_size", (10, 10))  # NEW

        if not food:  # NEW
            return "Up"  # NEW

        if percept["food_here"]:  # NEW
            # Already on food, collect it by staying in place briefly,  # NEW
            # then recompute the next target on the next cycle.  # NEW
            self.plan = []  # NEW
            self.target = None  # NEW

        if not self.plan or self.target not in food:  # NEW
            self.plan, self.target = self._build_path((x, y), food, walls, grid_size)  # NEW

        if not self.plan:  # NEW
            # If no path is found, pick any safe direction as fallback.  # NEW
            for move in ["Up", "Right", "Down", "Left"]:  # NEW
                nx, ny = x, y  # NEW
                if move == "Up":  # NEW
                    ny += 1  # NEW
                elif move == "Down":  # NEW
                    ny -= 1  # NEW
                elif move == "Left":  # NEW
                    nx -= 1  # NEW
                elif move == "Right":  # NEW
                    nx += 1  # NEW
                if 0 <= nx < grid_size[0] and 0 <= ny < grid_size[1] and (nx, ny) not in walls:  # NEW
                    return move  # NEW
            return "Up"  # NEW

        return self.plan.pop(0)  # NEW

    def _build_path(self, start, food_positions, walls, grid_size):  # NEW
        width, height = grid_size  # NEW
        queue = [(start, [])]  # NEW
        seen = {start}  # NEW
        directions = [  # NEW
            ("Up", (0, 1)),  # NEW
            ("Right", (1, 0)),  # NEW
            ("Down", (0, -1)),  # NEW
            ("Left", (-1, 0)),  # NEW
        ]  # NEW

        while queue:  # NEW
            (cx, cy), path = queue.pop(0)  # NEW
            if (cx, cy) in food_positions:  # NEW
                return path, (cx, cy)  # NEW

            for action, (dx, dy) in directions:  # NEW
                nxt = (cx + dx, cy + dy)  # NEW
                if (  # NEW
                    0 <= nxt[0] < width  # NEW
                    and 0 <= nxt[1] < height  # NEW
                    and nxt not in walls  # NEW
                    and nxt not in seen  # NEW
                ):  # NEW
                    seen.add(nxt)  # NEW
                    queue.append((nxt, path + [action]))  # NEW

        return [], None  # NEW


class GridGameGUI:
    """Tkinter wrapper that dynamically scales cell sizes to keep larger grids on screen."""

    def __init__(self, root, width=10, height=10, num_food=12, num_opponents=2, walls=None):
        self.root = root
        self.root.title("IT3012 - Scalable Multi-Agent Grid Hunt")

        self.env = VisualGridHuntGame(width=width, height=height, num_food=num_food, num_opponents=num_opponents,
                                      custom_walls=walls)
        self.agent = ModelBasedAgent()  # NEW: agent instance added

        # Dynamically calculate cell size so the total canvas fits nicely within a 600x600 window ceiling
        max_canvas_dim = 600
        self.cell_size = max(20, min(max_canvas_dim // self.env.width, max_canvas_dim // self.env.height))

        canvas_w = self.env.width * self.cell_size
        canvas_h = self.env.height * self.cell_size

        self.canvas = tk.Canvas(root, width=canvas_w, height=canvas_h, bg="white")
        self.canvas.pack()

        self.label = tk.Label(root, text="Score: 0 | Steps: 0", font=("Arial", 14))
        self.label.pack(pady=10)

        self.btn = tk.Button(root, text="Start Simulation", command=self.run_loop, font=("Arial", 12), bg="#000066",
                             fg="white")
        self.btn.pack(pady=5)

        self.draw_grid()

    def draw_grid(self):
        self.canvas.delete("all")

        for x in range(self.env.width):
            for y in range(self.env.height):
                x1 = x * self.cell_size
                y1 = (self.env.height - 1 - y) * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size

                color = "#f1f5f9" if (x, y) not in self.env.walls else "#64748b"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#cbd5e1")

                # Only draw text if cell is large enough
                if self.cell_size >= 40 and (x, y) in self.env.walls:
                    self.canvas.create_text(x1 + self.cell_size / 2, y1 + self.cell_size / 2, text="W", fill="white",
                                            font=("Arial", 8, "bold"))
        # Draw toxic traps
        for tx, ty in self.env.toxic_traps:
            offset = self.cell_size * 0.2  # CHANGED: was 0.25
            x1 = tx * self.cell_size + offset
            y1 = (self.env.height - 1 - ty) * self.cell_size + offset

            self.canvas.create_rectangle(
                x1,
                y1,
                x1 + self.cell_size * 0.6,  # CHANGED: was 0.5
                y1 + self.cell_size * 0.6,  # CHANGED: was 0.5
                fill="purple",
                outline="black"  # NEW: outline added
            )
        for fx, fy in self.env.food_positions:
            offset = self.cell_size * 0.25
            x1 = fx * self.cell_size + offset
            y1 = (self.env.height - 1 - fy) * self.cell_size + offset
            self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.5, y1 + self.cell_size * 0.5, fill="#f59e0b",
                                    outline="#d97706")

        for ox, oy in self.env.opponents:
            offset = self.cell_size * 0.2
            x1 = ox * self.cell_size + offset
            y1 = (self.env.height - 1 - oy) * self.cell_size + offset
            self.canvas.create_rectangle(x1, y1, x1 + self.cell_size * 0.6, y1 + self.cell_size * 0.6, fill="#990000",
                                         outline="#7a0000")

        ax, ay = self.env.agent_pos
        offset = self.cell_size * 0.15
        x1 = ax * self.cell_size + offset
        y1 = (self.env.height - 1 - ay) * self.cell_size + offset
        self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.7, y1 + self.cell_size * 0.7, fill="#000066",
                                outline="#1e3a8a")

    def run_loop(self):
        self.btn.config(state="disabled")

        def step():
            if not self.env.is_done():
                percept = self.env.get_percept()  # CHANGED: was random.choice(...)
                action = self.agent.sense_and_act(percept)  # CHANGED
                self.env.execute_action(action)

                self.draw_grid()
                self.label.config(text=f"Score: {self.env.score} | Steps: {self.env.steps} | Action: {action}")
                self.root.after(250, step)
            else:
                end_text = f"Collision! Game Over! Final Score: {self.env.score}" if self.env.collision else f"Finished! Final Score: {self.env.score}"
                self.label.config(text=end_text)
                self.btn.config(state="normal")

        step()


if __name__ == "__main__":
    root = tk.Tk()
    # Try a larger grid size like 12x12 with 15 food and 3 opponents!
    app = GridGameGUI(root, width=12, height=12, num_food=15, num_opponents=0)
    root.mainloop()

# visual_grid_game.py
import random
import tkinter as tk

# --- Orientation model -------------------------------------------------
# The agent now has a heading, and moves/senses relative to it (like a
# robot vacuum), instead of teleporting on absolute Up/Down/Left/Right
# commands. This is what lets get_percept() stay purely local:
# "is there a wall in front of me" no longer requires knowing where
# "me" is on the grid.
DIRECTIONS = ['Up', 'Right', 'Down', 'Left']  # clockwise order
DIRECTION_VECTORS = {
    'Up': (0, 1),
    'Right': (1, 0),
    'Down': (0, -1),
    'Left': (-1, 0),
}


class VisualGridHuntGame:
    """A flexible Pacman-style grid environment with support for configurable opponents and larger scales."""

    def __init__(self, width=10, height=10, num_food=10, num_opponents=2, custom_walls=None):
        self.width = width
        self.height = height
        self.agent_pos = [0, 0]  # Starting position (x, y) - ground truth, kept by the ENVIRONMENT only
        self.facing = 'Up'       # Ground truth heading - the agent is not told this coordinate either

        self._num_food = num_food
        self._num_opponents = num_opponents

        if custom_walls is not None:
            self.walls = set(custom_walls)
        else:
            # A near-enclosed 5x5 room with a SINGLE one-cell doorway at
            # (3, 1). This is deliberately adversarial for a pure
            # left-turn-on-wall reflex rule: verified by simulation, a
            # SimpleReflexAgent that ends up inside this room revisits a
            # (position, heading) it has already seen within ~1-7 steps
            # every time, i.e. it cycles instead of finding the one exit.
            # A ModelBasedAgent placed in the same room reliably escapes
            # through the doorway in ~12 steps because it can tell which
            # neighbouring cells it hasn't tried yet. See TRAP_ROOM_START
            # below to drop an agent straight into this room for Step 1.2/1.3.
            self.walls = {
                (1, 1), (1, 2), (1, 3), (1, 4), (1, 5),
                (2, 1), (2, 5),
                (3, 5),
                (4, 1), (4, 5),
                (5, 1), (5, 2), (5, 3), (5, 4), (5, 5),
                # (3, 1) is intentionally left open -- the room's only door.
                (8, 8), (8, 7), (7, 8),
            }

        # Dynamically generate random food positions avoiding walls and agent start
        self.food_positions = set()
        while len(self.food_positions) < num_food:
            fx = random.randint(0, self.width - 1)
            fy = random.randint(0, self.height - 1)
            pos_tuple = (fx, fy)
            if pos_tuple != (0, 0) and pos_tuple not in self.walls:
                self.food_positions.add(pos_tuple)
        # Guarantee at least one food item inside the U-trap so the failure
        # mode in Step 1.2 is actually reachable/enticing.
        self.food_positions.add((3, 3))

        # Generate toxic traps
        self.toxic_traps = set()
        while len(self.toxic_traps) < 4:
            tx = random.randint(0, self.width - 1)
            ty = random.randint(0, self.height - 1)
            trap = (tx, ty)
            if (
                trap != (0, 0)
                and trap not in self.walls
                and trap not in self.food_positions
            ):
                self.toxic_traps.add(trap)

        # Generate adversarial opponents
        self.opponents = []
        while len(self.opponents) < num_opponents:
            ox = random.randint(0, self.width - 1)
            oy = random.randint(0, self.height - 1)
            op_pos = [ox, oy]
            if tuple(op_pos) != (0, 0) and tuple(op_pos) not in self.walls and tuple(op_pos) not in self.food_positions:
                self.opponents.append(op_pos)

        self.score = 0
        self.steps = 0
        self.collision = False

    def reset(self):
        """Re-roll food/toxin/opponent layout and put the agent back at the
        start, keeping the same walls, so two different agents can be
        compared on a fresh run without changing the map."""
        self.agent_pos = [0, 0]
        self.facing = 'Up'
        self.score = 0
        self.steps = 0
        self.collision = False

        self.food_positions = set()
        while len(self.food_positions) < self._num_food:
            fx = random.randint(0, self.width - 1)
            fy = random.randint(0, self.height - 1)
            pos_tuple = (fx, fy)
            if pos_tuple != (0, 0) and pos_tuple not in self.walls:
                self.food_positions.add(pos_tuple)
        self.food_positions.add((3, 3))

        self.toxic_traps = set()
        while len(self.toxic_traps) < 4:
            tx = random.randint(0, self.width - 1)
            ty = random.randint(0, self.height - 1)
            trap = (tx, ty)
            if trap != (0, 0) and trap not in self.walls and trap not in self.food_positions:
                self.toxic_traps.add(trap)

        self.opponents = []
        while len(self.opponents) < self._num_opponents:
            ox = random.randint(0, self.width - 1)
            oy = random.randint(0, self.height - 1)
            op_pos = [ox, oy]
            if tuple(op_pos) != (0, 0) and tuple(op_pos) not in self.walls and tuple(op_pos) not in self.food_positions:
                self.opponents.append(op_pos)

    # ------------------------------------------------------------------
    # PARTIAL OBSERVABILITY: get_percept() used to hand back agent_pos and
    # opponent_positions verbatim (full global state). Now it only reports
    # booleans about the single cell the agent occupies and the single
    # cell it is facing -- exactly what an on-board sensor could plausibly
    # report in the real world.
    # ------------------------------------------------------------------
    def get_percept(self) -> dict:
        ax, ay = self.agent_pos
        dx, dy = DIRECTION_VECTORS[self.facing]
        ahead = (ax + dx, ay + dy)

        out_of_bounds = not (0 <= ahead[0] < self.width and 0 <= ahead[1] < self.height)
        wall_ahead = out_of_bounds or (ahead in self.walls)

        pos_tuple = tuple(self.agent_pos)

        # Opponents are still not given as coordinates -- only "is one
        # touching me right now", which a bump/proximity sensor could do.
        opponent_adjacent = any(
            abs(op[0] - ax) + abs(op[1] - ay) <= 1 for op in self.opponents
        )

        return {
            'wall_ahead': wall_ahead,                       # local: cell I'm facing is blocked/off-grid
            'food_here': pos_tuple in self.food_positions,   # local: food on my current square
            'toxin_here': pos_tuple in self.toxic_traps,     # local: standing on a toxic tile
            'opponent_adjacent': opponent_adjacent,          # local: an opponent is touching/next to me
            'facing': self.facing,                            # the agent may know its own heading, not its (x, y)
            'collision': self.collision,
            'score': self.score,
            'remaining_food': len(self.food_positions),
        }

    def _rotate(self, step: int):
        idx = DIRECTIONS.index(self.facing)
        self.facing = DIRECTIONS[(idx + step) % 4]

    def execute_action(self, action: str):
        self.steps += 1

        if action == 'turn_left':
            self._rotate(-1)
        elif action == 'turn_right':
            self._rotate(1)
        elif action == 'move_forward':
            dx, dy = DIRECTION_VECTORS[self.facing]
            target = (self.agent_pos[0] + dx, self.agent_pos[1] + dy)
            out_of_bounds = not (0 <= target[0] < self.width and 0 <= target[1] < self.height)
            if out_of_bounds or target in self.walls:
                self.score -= 5  # bumped into a wall / the edge of the grid
            else:
                self.agent_pos = [target[0], target[1]]
        elif action == 'suck':
            pos_tuple = tuple(self.agent_pos)
            if pos_tuple in self.food_positions:
                self.food_positions.remove(pos_tuple)
                self.score += 20
            else:
                self.score -= 1  # sucked on an empty square

        # Passive toxin damage: hurts every step you stand on the tile.
        if tuple(self.agent_pos) in self.toxic_traps:
            self.score -= 15

        # Opponents wander randomly, same as before.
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


# ==========================================================================
# Step 1.2: The Simple Reflex Agent (Implementation & Failure)
#
# Strictly IF-THEN. No __init__, no memory of any kind -- every decision is
# a pure function of the current percept. Because it can't remember which
# cells it has already visited, this agent is exactly the kind of "wall
# follower" that gets caught bouncing forever inside a U-shaped pocket:
#   wall ahead -> turn_left -> (new) wall ahead -> turn_left -> ... forever.
# ==========================================================================
class SimpleReflexAgent:
    def sense_and_act(self, percept: dict) -> str:
        if percept['food_here']:
            return 'suck'
        elif percept['wall_ahead']:
            return 'turn_left'
        else:
            return 'move_forward'


# ==========================================================================
# Step 1.3: The Model-Based Agent (Memory & State)
#
# The percept still never reveals absolute (x, y) -- so to have any state
# worth keeping, the agent must build its own internal model by dead
# reckoning: starting from an assumed origin/heading, it updates its
# *believed* position and heading every step from (last_action, whether
# that action succeeded), then remembers which believed cells it has
# already visited. That memory is what lets it recognize "I've been here
# before, this is a loop" and pick a different way out, instead of
# repeating the same left turn forever.
# ==========================================================================
class ModelBasedAgent:
    def __init__(self):
        self.pos = (0, 0)          # believed position (relative to where it woke up)
        self.facing = 'Up'         # believed heading
        self.visited = {(0, 0)}    # memory: believed cells already visited
        self.last_action = None
        self.last_wall_ahead = False

    def _left_of(self, heading):
        return DIRECTIONS[(DIRECTIONS.index(heading) - 1) % 4]

    def _right_of(self, heading):
        return DIRECTIONS[(DIRECTIONS.index(heading) + 1) % 4]

    def _cell_towards(self, heading):
        dx, dy = DIRECTION_VECTORS[heading]
        return (self.pos[0] + dx, self.pos[1] + dy)

    def sense_and_act(self, percept: dict) -> str:
        # --- 1. Transition model: update belief state from the last action ---
        if self.last_action == 'turn_left':
            self.facing = self._left_of(self.facing)
        elif self.last_action == 'turn_right':
            self.facing = self._right_of(self.facing)
        elif self.last_action == 'move_forward' and not self.last_wall_ahead:
            self.pos = self._cell_towards(self.facing)

        self.visited.add(self.pos)

        # --- 2. Memory-augmented IF-THEN rules ---
        if percept['food_here']:
            action = 'suck'
        elif percept['wall_ahead']:
            left_cell = self._cell_towards(self._left_of(self.facing))
            right_cell = self._cell_towards(self._right_of(self.facing))

            if right_cell not in self.visited:
                action = 'turn_right'
            elif left_cell not in self.visited:
                action = 'turn_left'
            else:
                # Both neighbours already explored (a dead-end/pocket) --
                # keep rotating so we eventually face back the way we came.
                action = 'turn_right'
        else:
            ahead_cell = self._cell_towards(self.facing)
            if ahead_cell in self.visited:
                # Don't blindly retrace steps -- peel off toward an
                # unexplored side if one exists.
                left_cell = self._cell_towards(self._left_of(self.facing))
                action = 'turn_left' if left_cell not in self.visited else 'move_forward'
            else:
                action = 'move_forward'

        # --- 3. Remember this step for the next update ---
        self.last_action = action
        self.last_wall_ahead = percept['wall_ahead']
        return action


# Drop an agent here (inside the walled room, facing the back wall) to
# reliably reproduce Step 1.2's "trapped in a corner" failure and Step
# 1.3's "finds the alternate path out" success -- see run_console_demo().
TRAP_ROOM_START = {'pos': (2, 2), 'facing': 'Up'}


def run_console_demo(steps=25):
    """Headless (no tkinter window) demonstration for Steps 1.2 and 1.3:
    drop each agent at TRAP_ROOM_START, inside the walled room, and print
    what it does every step so you can see the SimpleReflexAgent cycle
    forever while the ModelBasedAgent finds the door and leaves."""
    for label, AgentClass in [("SimpleReflexAgent", SimpleReflexAgent), ("ModelBasedAgent", ModelBasedAgent)]:
        print(f"\n--- {label} ---")
        env = VisualGridHuntGame(width=10, height=10, num_food=0, num_opponents=0)
        env.food_positions = set()  # remove distractions for this demo
        env.agent_pos = list(TRAP_ROOM_START['pos'])
        env.facing = TRAP_ROOM_START['facing']
        agent = AgentClass()
        seen_states = set()

        for i in range(steps):
            percept = env.get_percept()
            action = agent.sense_and_act(percept)
            env.execute_action(action)
            state = (tuple(env.agent_pos), env.facing)
            repeat_tag = "  <-- repeats a state already seen (looping)" if state in seen_states else ""
            seen_states.add(state)
            print(f"  step {i+1:2d}: action={action:<12} -> pos={tuple(env.agent_pos)} facing={env.facing}{repeat_tag}")
            if env.agent_pos[1] == 0:  # escaped through the door at row y=1 into y=0
                print("  Escaped the room!")
                break


class GridGameGUI:
    """Tkinter wrapper that dynamically scales cell sizes to keep larger grids on screen."""

    def __init__(self, root, width=10, height=10, num_food=12, num_opponents=2, walls=None):
        self.root = root
        self.root.title("IT3012 - Scalable Multi-Agent Grid Hunt")

        self.env = VisualGridHuntGame(width=width, height=height, num_food=num_food, num_opponents=num_opponents,
                                      custom_walls=walls)

        # Dynamically calculate cell size so the total canvas fits nicely within a 600x600 window ceiling
        max_canvas_dim = 600
        self.cell_size = max(20, min(max_canvas_dim // self.env.width, max_canvas_dim // self.env.height))

        canvas_w = self.env.width * self.cell_size
        canvas_h = self.env.height * self.cell_size

        self.canvas = tk.Canvas(root, width=canvas_w, height=canvas_h, bg="white")
        self.canvas.pack()

        self.label = tk.Label(root, text="Score: 0 | Steps: 0", font=("Arial", 14))
        self.label.pack(pady=10)

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=5)

        self.reflex_btn = tk.Button(btn_frame, text="Run Simple Reflex Agent",
                                    command=lambda: self.run_agent(SimpleReflexAgent()),
                                    font=("Arial", 12), bg="#000066", fg="white")
        self.reflex_btn.grid(row=0, column=0, padx=5)

        self.model_btn = tk.Button(btn_frame, text="Run Model-Based Agent",
                                   command=lambda: self.run_agent(ModelBasedAgent()),
                                   font=("Arial", 12), bg="#065f46", fg="white")
        self.model_btn.grid(row=0, column=1, padx=5)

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

        for fx, fy in self.env.food_positions:
            offset = self.cell_size * 0.25
            x1 = fx * self.cell_size + offset
            y1 = (self.env.height - 1 - fy) * self.cell_size + offset
            self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.5, y1 + self.cell_size * 0.5, fill="#f59e0b",
                                    outline="#d97706")

        for tx, ty in self.env.toxic_traps:
            offset = self.cell_size * 0.25
            x1 = tx * self.cell_size + offset
            y1 = (self.env.height - 1 - ty) * self.cell_size + offset
            self.canvas.create_rectangle(
                x1,
                y1,
                x1 + self.cell_size * 0.5,
                y1 + self.cell_size * 0.5,
                fill="purple"
            )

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
        cx = x1 + self.cell_size * 0.35
        cy = y1 + self.cell_size * 0.35
        self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.7, y1 + self.cell_size * 0.7, fill="#000066",
                                outline="#1e3a8a")

        # Facing indicator: a short line from the agent's centre pointing
        # the way it's heading, so you can actually see turn_left/right
        # working during the simulation.
        fdx, fdy = DIRECTION_VECTORS[self.env.facing]
        self.canvas.create_line(cx, cy, cx + fdx * self.cell_size * 0.4, cy - fdy * self.cell_size * 0.4,
                                fill="#facc15", width=3)

    def run_agent(self, agent):
        """Reset the environment (same walls, fresh food/toxin layout) and
        let the given agent (SimpleReflexAgent or ModelBasedAgent) drive
        the simulation via sense -> act -> execute."""
        self.env.reset()
        self.reflex_btn.config(state="disabled")
        self.model_btn.config(state="disabled")

        def step():
            if not self.env.is_done():
                percept = self.env.get_percept()
                action = agent.sense_and_act(percept)
                self.env.execute_action(action)

                self.draw_grid()
                self.label.config(text=f"Score: {self.env.score} | Steps: {self.env.steps} | Action: {action}")
                self.root.after(250, step)
            else:
                end_text = f"Collision! Game Over! Final Score: {self.env.score}" if self.env.collision else f"Finished! Final Score: {self.env.score}"
                self.label.config(text=end_text)
                self.reflex_btn.config(state="normal")
                self.model_btn.config(state="normal")

        step()


if __name__ == "__main__":
    import sys

    if "--console-demo" in sys.argv:
        # No GUI/tkinter needed -- run: python visual_grid_game.py --console-demo
        run_console_demo()
    else:
        root = tk.Tk()
        # Try a larger grid size like 12x12 with 15 food and 3 opponents!
        app = GridGameGUI(root, width=12, height=12, num_food=15, num_opponents=0)
        root.mainloop()
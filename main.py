import random
import tkinter as tk
from pathlib import Path


CELL_SIZE = 24
GRID_WIDTH = 24
GRID_HEIGHT = 20
START_SPEED_MS = 135
MIN_SPEED_MS = 58
SPEED_STEP_MS = 4

BG_COLOR = "#111827"
PANEL_COLOR = "#0f172a"
GRID_COLOR = "#1f2937"
SNAKE_HEAD = "#22c55e"
SNAKE_BODY = "#16a34a"
FOOD_COLOR = "#ef4444"
TEXT_COLOR = "#e5e7eb"
MUTED_TEXT = "#94a3b8"
ACCENT = "#38bdf8"


class SnakeGame:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Snake")
        self.root.resizable(False, False)

        self.width_px = GRID_WIDTH * CELL_SIZE
        self.height_px = GRID_HEIGHT * CELL_SIZE
        self.score_file = Path(__file__).with_name("best_score.txt")

        self.best_score = self.load_best_score()
        self.score = 0
        self.direction = "Right"
        self.next_direction = "Right"
        self.running = False
        self.paused = False
        self.after_id = None

        self.snake = []
        self.food = (0, 0)

        self.build_ui()
        self.bind_keys()
        self.reset()

    def build_ui(self) -> None:
        self.root.configure(bg=PANEL_COLOR)

        header = tk.Frame(self.root, bg=PANEL_COLOR, padx=14, pady=10)
        header.pack(fill="x")

        self.score_label = tk.Label(
            header,
            text="Score: 0",
            fg=TEXT_COLOR,
            bg=PANEL_COLOR,
            font=("Segoe UI", 13, "bold"),
        )
        self.score_label.pack(side="left")

        self.best_label = tk.Label(
            header,
            text=f"Best: {self.best_score}",
            fg=MUTED_TEXT,
            bg=PANEL_COLOR,
            font=("Segoe UI", 11),
        )
        self.best_label.pack(side="right")

        self.canvas = tk.Canvas(
            self.root,
            width=self.width_px,
            height=self.height_px,
            bg=BG_COLOR,
            highlightthickness=0,
        )
        self.canvas.pack(padx=12, pady=(0, 12))

        footer = tk.Frame(self.root, bg=PANEL_COLOR, padx=14)
        footer.pack(fill="x", pady=(0, 12))

        self.status_label = tk.Label(
            footer,
            text="Arrow/WASD: Move    Space: Pause    Enter: Restart",
            fg=MUTED_TEXT,
            bg=PANEL_COLOR,
            font=("Segoe UI", 10),
        )
        self.status_label.pack(side="left")

    def bind_keys(self) -> None:
        for key in ("<Up>", "<Down>", "<Left>", "<Right>"):
            self.root.bind(key, self.change_direction)
        self.root.bind("w", lambda _: self.set_direction("Up"))
        self.root.bind("W", lambda _: self.set_direction("Up"))
        self.root.bind("s", lambda _: self.set_direction("Down"))
        self.root.bind("S", lambda _: self.set_direction("Down"))
        self.root.bind("a", lambda _: self.set_direction("Left"))
        self.root.bind("A", lambda _: self.set_direction("Left"))
        self.root.bind("d", lambda _: self.set_direction("Right"))
        self.root.bind("D", lambda _: self.set_direction("Right"))
        self.root.bind("<space>", lambda _: self.toggle_pause())
        self.root.bind("<Return>", lambda _: self.reset())

    def load_best_score(self) -> int:
        try:
            return int(self.score_file.read_text(encoding="utf-8").strip())
        except (FileNotFoundError, ValueError):
            return 0

    def save_best_score(self) -> None:
        if self.score > self.best_score:
            self.best_score = self.score
            self.score_file.write_text(str(self.best_score), encoding="utf-8")

    def reset(self) -> None:
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

        center_x = GRID_WIDTH // 2
        center_y = GRID_HEIGHT // 2
        self.snake = [
            (center_x, center_y),
            (center_x - 1, center_y),
            (center_x - 2, center_y),
        ]
        self.score = 0
        self.direction = "Right"
        self.next_direction = "Right"
        self.running = True
        self.paused = False
        self.spawn_food()
        self.update_labels()
        self.status_label.config(
            text="Arrow/WASD: Move    Space: Pause    Enter: Restart",
            fg=MUTED_TEXT,
        )
        self.draw()
        self.schedule_next_tick()

    def change_direction(self, event: tk.Event) -> None:
        self.set_direction(event.keysym)

    def set_direction(self, new_direction: str) -> None:
        opposites = {
            "Up": "Down",
            "Down": "Up",
            "Left": "Right",
            "Right": "Left",
        }
        if self.running and new_direction != opposites[self.direction]:
            self.next_direction = new_direction

    def toggle_pause(self) -> None:
        if not self.running:
            return

        self.paused = not self.paused
        if self.paused:
            self.status_label.config(text="Paused    Space: Resume    Enter: Restart", fg=ACCENT)
        else:
            self.status_label.config(
                text="Arrow/WASD: Move    Space: Pause    Enter: Restart",
                fg=MUTED_TEXT,
            )
            self.schedule_next_tick()

    def schedule_next_tick(self) -> None:
        if self.running and not self.paused:
            delay = max(MIN_SPEED_MS, START_SPEED_MS - self.score * SPEED_STEP_MS)
            self.after_id = self.root.after(delay, self.tick)

    def tick(self) -> None:
        if not self.running or self.paused:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = {
            "Up": (0, -1),
            "Down": (0, 1),
            "Left": (-1, 0),
            "Right": (1, 0),
        }[self.direction]
        new_head = (head_x + dx, head_y + dy)

        if self.hit_wall(new_head) or new_head in self.snake:
            self.game_over()
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 1
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_labels()
        self.draw()
        self.schedule_next_tick()

    def hit_wall(self, point: tuple[int, int]) -> bool:
        x, y = point
        return x < 0 or x >= GRID_WIDTH or y < 0 or y >= GRID_HEIGHT

    def spawn_food(self) -> None:
        open_cells = [
            (x, y)
            for x in range(GRID_WIDTH)
            for y in range(GRID_HEIGHT)
            if (x, y) not in self.snake
        ]
        self.food = random.choice(open_cells)

    def update_labels(self) -> None:
        self.score_label.config(text=f"Score: {self.score}")
        self.best_label.config(text=f"Best: {max(self.best_score, self.score)}")

    def draw(self) -> None:
        self.canvas.delete("all")
        self.draw_grid()

        food_x, food_y = self.food
        self.draw_cell(food_x, food_y, FOOD_COLOR, padding=4, oval=True)

        for index, (x, y) in enumerate(self.snake):
            color = SNAKE_HEAD if index == 0 else SNAKE_BODY
            self.draw_cell(x, y, color, padding=2)

    def draw_grid(self) -> None:
        for x in range(0, self.width_px, CELL_SIZE):
            self.canvas.create_line(x, 0, x, self.height_px, fill=GRID_COLOR)
        for y in range(0, self.height_px, CELL_SIZE):
            self.canvas.create_line(0, y, self.width_px, y, fill=GRID_COLOR)

    def draw_cell(self, x: int, y: int, color: str, padding: int, oval: bool = False) -> None:
        x1 = x * CELL_SIZE + padding
        y1 = y * CELL_SIZE + padding
        x2 = (x + 1) * CELL_SIZE - padding
        y2 = (y + 1) * CELL_SIZE - padding
        if oval:
            self.canvas.create_oval(x1, y1, x2, y2, fill=color, outline="")
        else:
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")

    def game_over(self) -> None:
        self.running = False
        self.save_best_score()
        self.update_labels()
        self.draw()

        self.canvas.create_rectangle(
            0,
            0,
            self.width_px,
            self.height_px,
            fill="#020617",
            stipple="gray50",
            outline="",
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 - 22,
            text="Game Over",
            fill=TEXT_COLOR,
            font=("Segoe UI", 26, "bold"),
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 + 18,
            text=f"Score: {self.score}    Best: {self.best_score}",
            fill=MUTED_TEXT,
            font=("Segoe UI", 13),
        )
        self.canvas.create_text(
            self.width_px // 2,
            self.height_px // 2 + 52,
            text="Press Enter to restart",
            fill=ACCENT,
            font=("Segoe UI", 12, "bold"),
        )
        self.status_label.config(text="Game Over    Enter: Restart", fg=FOOD_COLOR)

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    SnakeGame().run()

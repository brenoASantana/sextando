import math
import random
import sys
from dataclasses import dataclass

import pygame


WIDTH, HEIGHT = 1200, 720
FPS = 120
TITLE = "Sextando"

LANE_COUNT = 4
LANE_KEYS = [pygame.K_d, pygame.K_f, pygame.K_j, pygame.K_k]
LANE_LABELS = ["D", "F", "J", "K"]
LANE_COLORS = [
    (255, 99, 132),
    (255, 205, 86),
    (75, 192, 192),
    (54, 162, 235),
]

BPM = 128
SONG_DURATION = 80.0
BEAT = 60.0 / BPM
TRAVEL_TIME = 1.8
HIT_LINE_Y = HEIGHT - 140
NOTE_RADIUS = 24

WINDOW_SICK = 0.045
WINDOW_GOOD = 0.090
WINDOW_BAD = 0.140
WINDOW_MISS = 0.185

SCORE_VALUES = {
    "SICK": 350,
    "GOOD": 200,
    "BAD": 80,
    "MISS": -20,
}
HEALTH_VALUES = {
    "SICK": 0.02,
    "GOOD": 0.01,
    "BAD": -0.03,
    "MISS": -0.08,
}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass
class Note:
    lane: int
    time: float
    judged: bool = False


class SextandoGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_huge = pygame.font.SysFont("verdana", 72, bold=True)
        self.font_big = pygame.font.SysFont("verdana", 40, bold=True)
        self.font_main = pygame.font.SysFont("verdana", 28, bold=True)
        self.font_small = pygame.font.SysFont("verdana", 20)

        self.lane_width = 120
        total_lane_width = self.lane_width * LANE_COUNT
        self.lane_start_x = (WIDTH - total_lane_width) // 2
        self.note_speed = (HIT_LINE_Y + 50) / TRAVEL_TIME

        self.rng = random.Random(26)
        self.notes: list[Note] = []
        self.state = "menu"
        self.song_time = 0.0
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.health = 1.0
        self.judgement = ""
        self.judgement_time = 0.0

        self.last_key_flash = [0.0 for _ in range(LANE_COUNT)]
        self.generate_chart()

    def generate_chart(self) -> None:
        self.notes.clear()

        t = 2.0
        density = 0.58

        while t < SONG_DURATION:
            lane_count = 1
            if self.rng.random() < 0.18:
                lane_count = 2

            lanes = self.rng.sample(range(LANE_COUNT), lane_count)
            for lane in lanes:
                self.notes.append(Note(lane=lane, time=t))

            if self.rng.random() < density:
                t += BEAT / 2.0
            else:
                t += BEAT

            if int(t) % 16 == 0:
                density = 0.45 + self.rng.random() * 0.4

        self.notes.sort(key=lambda n: n.time)

    def reset_run(self) -> None:
        for note in self.notes:
            note.judged = False
        self.song_time = 0.0
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.health = 1.0
        self.judgement = ""
        self.judgement_time = 0.0
        self.last_key_flash = [0.0 for _ in range(LANE_COUNT)]
        self.state = "playing"

    def register_judgement(self, result: str) -> None:
        self.judgement = result
        self.judgement_time = 0.18
        self.score += SCORE_VALUES[result]
        self.health = clamp(self.health + HEALTH_VALUES[result], 0.0, 1.0)

        if result == "MISS":
            self.combo = 0
        else:
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)

    def try_hit_lane(self, lane: int) -> None:
        candidates = [
            note
            for note in self.notes
            if (not note.judged) and note.lane == lane and abs(note.time - self.song_time) <= WINDOW_MISS
        ]

        if not candidates:
            self.register_judgement("MISS")
            return

        note = min(candidates, key=lambda n: abs(n.time - self.song_time))
        diff = abs(note.time - self.song_time)
        note.judged = True

        if diff <= WINDOW_SICK:
            self.register_judgement("SICK")
        elif diff <= WINDOW_GOOD:
            self.register_judgement("GOOD")
        else:
            self.register_judgement("BAD")

    def update(self, dt: float) -> None:
        if self.state != "playing":
            return

        self.song_time += dt

        for note in self.notes:
            if not note.judged and self.song_time - note.time > WINDOW_MISS:
                note.judged = True
                self.register_judgement("MISS")

        if self.judgement_time > 0:
            self.judgement_time = max(0.0, self.judgement_time - dt)

        for i in range(LANE_COUNT):
            self.last_key_flash[i] = max(0.0, self.last_key_flash[i] - dt)

        if self.song_time >= SONG_DURATION:
            self.state = "result"

        if self.health <= 0.0:
            self.state = "failed"

    def draw_background(self) -> None:
        self.screen.fill((8, 11, 21))

        sweep = (math.sin(self.song_time * 1.2) + 1.0) * 0.5
        top_color = (
            int(18 + 40 * sweep),
            int(26 + 35 * (1.0 - sweep)),
            int(48 + 26 * sweep),
        )
        bottom_color = (5, 8, 18)

        for y in range(HEIGHT):
            lerp = y / HEIGHT
            color = (
                int(top_color[0] * (1 - lerp) + bottom_color[0] * lerp),
                int(top_color[1] * (1 - lerp) + bottom_color[1] * lerp),
                int(top_color[2] * (1 - lerp) + bottom_color[2] * lerp),
            )
            pygame.draw.line(self.screen, color, (0, y), (WIDTH, y))

        for i in range(18):
            x = (self.song_time * 42 + i * 76) % (WIDTH + 200) - 100
            y = 60 + i * 32
            radius = 80 + (i % 4) * 18
            alpha = 40 if i % 2 == 0 else 24
            surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (255, 255, 255, alpha), (radius, radius), radius)
            self.screen.blit(surf, (x - radius, y - radius), special_flags=pygame.BLEND_RGBA_ADD)

    def draw_lanes(self) -> None:
        for i in range(LANE_COUNT):
            x = self.lane_start_x + i * self.lane_width
            rect = pygame.Rect(x, 0, self.lane_width, HEIGHT)

            base = (20, 26, 44)
            pygame.draw.rect(self.screen, base, rect)

            border = (58, 70, 108)
            pygame.draw.rect(self.screen, border, rect, 2)

            if self.last_key_flash[i] > 0:
                intensity = int(90 + 130 * self.last_key_flash[i])
                flash = pygame.Surface((self.lane_width - 8, HEIGHT - 8), pygame.SRCALPHA)
                pygame.draw.rect(flash, (*LANE_COLORS[i], intensity), flash.get_rect(), border_radius=12)
                self.screen.blit(flash, (x + 4, 4), special_flags=pygame.BLEND_RGBA_ADD)

        pygame.draw.line(
            self.screen,
            (240, 245, 255),
            (self.lane_start_x - 8, HIT_LINE_Y),
            (self.lane_start_x + self.lane_width * LANE_COUNT + 8, HIT_LINE_Y),
            4,
        )

        for i, label in enumerate(LANE_LABELS):
            text = self.font_main.render(label, True, (250, 250, 250))
            x = self.lane_start_x + i * self.lane_width + self.lane_width // 2 - text.get_width() // 2
            y = HIT_LINE_Y + 20
            self.screen.blit(text, (x, y))

    def draw_notes(self) -> None:
        for note in self.notes:
            if note.judged:
                continue

            y = HIT_LINE_Y - (note.time - self.song_time) * self.note_speed
            if y < -80 or y > HEIGHT + 80:
                continue

            x = self.lane_start_x + note.lane * self.lane_width + self.lane_width // 2
            color = LANE_COLORS[note.lane]
            pygame.draw.circle(self.screen, (255, 255, 255), (int(x), int(y)), NOTE_RADIUS + 4)
            pygame.draw.circle(self.screen, color, (int(x), int(y)), NOTE_RADIUS)

    def draw_hud(self) -> None:
        title = self.font_big.render("SEXTANDO", True, (255, 255, 255))
        self.screen.blit(title, (36, 24))

        bpm_text = self.font_small.render(f"BPM {BPM}", True, (190, 205, 255))
        self.screen.blit(bpm_text, (42, 76))

        score_text = self.font_main.render(f"SCORE {self.score}", True, (245, 245, 245))
        combo_text = self.font_main.render(f"COMBO {self.combo}", True, (245, 245, 245))
        self.screen.blit(score_text, (42, 116))
        self.screen.blit(combo_text, (42, 152))

        bar_x, bar_y, bar_w, bar_h = 42, 200, 280, 24
        pygame.draw.rect(self.screen, (35, 35, 45), (bar_x, bar_y, bar_w, bar_h), border_radius=10)
        fill_w = int(bar_w * self.health)
        health_color = (76, 232, 128) if self.health > 0.4 else (255, 136, 78)
        pygame.draw.rect(self.screen, health_color, (bar_x, bar_y, fill_w, bar_h), border_radius=10)
        pygame.draw.rect(self.screen, (230, 230, 230), (bar_x, bar_y, bar_w, bar_h), 2, border_radius=10)

        if self.judgement and self.judgement_time > 0:
            color_map = {
                "SICK": (86, 255, 158),
                "GOOD": (122, 196, 255),
                "BAD": (255, 183, 89),
                "MISS": (255, 99, 99),
            }
            size_boost = int(8 * self.judgement_time)
            font = pygame.font.SysFont("verdana", 52 + size_boost, bold=True)
            text = font.render(self.judgement, True, color_map[self.judgement])
            self.screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 54))

        progress = clamp(self.song_time / SONG_DURATION, 0.0, 1.0)
        p_x, p_y, p_w, p_h = WIDTH - 360, 34, 300, 14
        pygame.draw.rect(self.screen, (40, 46, 68), (p_x, p_y, p_w, p_h), border_radius=8)
        pygame.draw.rect(self.screen, (154, 222, 255), (p_x, p_y, int(p_w * progress), p_h), border_radius=8)

    def draw_menu(self) -> None:
        self.draw_background()
        logo = self.font_huge.render("SEXTANDO", True, (255, 255, 255))
        subtitle = self.font_main.render("Ritmo de sexta em 4 lanes", True, (180, 205, 255))
        hint = self.font_main.render("Pressione ENTER para comecar", True, (255, 255, 255))
        keys = self.font_small.render("Controles: D F J K", True, (186, 194, 222))

        self.screen.blit(logo, (WIDTH // 2 - logo.get_width() // 2, 200))
        self.screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 290))
        self.screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 370))
        self.screen.blit(keys, (WIDTH // 2 - keys.get_width() // 2, 410))

    def draw_end_screen(self, failed: bool) -> None:
        self.draw_background()
        status = "VOCE FALHOU" if failed else "MUSICA CONCLUIDA"
        color = (255, 100, 100) if failed else (120, 240, 168)

        title = self.font_big.render(status, True, color)
        score = self.font_main.render(f"Score: {self.score}", True, (245, 245, 245))
        combo = self.font_main.render(f"Max Combo: {self.max_combo}", True, (245, 245, 245))
        retry = self.font_main.render("R para reiniciar | ESC para sair", True, (220, 230, 255))

        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 220))
        self.screen.blit(score, (WIDTH // 2 - score.get_width() // 2, 310))
        self.screen.blit(combo, (WIDTH // 2 - combo.get_width() // 2, 350))
        self.screen.blit(retry, (WIDTH // 2 - retry.get_width() // 2, 430))

    def draw_play_scene(self) -> None:
        self.draw_background()
        self.draw_lanes()
        self.draw_notes()
        self.draw_hud()

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif self.state == "menu" and event.key == pygame.K_RETURN:
                        self.reset_run()
                    elif self.state in {"result", "failed"} and event.key == pygame.K_r:
                        self.reset_run()
                    elif self.state == "playing":
                        for lane, key in enumerate(LANE_KEYS):
                            if event.key == key:
                                self.last_key_flash[lane] = 0.5
                                self.try_hit_lane(lane)

            self.update(dt)

            if self.state == "menu":
                self.draw_menu()
            elif self.state == "playing":
                self.draw_play_scene()
            elif self.state == "result":
                self.draw_end_screen(failed=False)
            elif self.state == "failed":
                self.draw_end_screen(failed=True)

            pygame.display.flip()

        pygame.quit()
        sys.exit(0)


if __name__ == "__main__":
    SextandoGame().run()

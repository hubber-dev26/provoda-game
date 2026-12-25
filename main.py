import pygame
import random
import math
import array

# Инициализация звука и Pygame
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Провода")
clock = pygame.time.Clock()

# Цвета из оригинального кода
COLORS = [
    (255, 51, 51),    # Красный
    (51, 153, 255),   # Синий
    (255, 204, 26),   # Жёлтый
    (51, 230, 77),    # Зелёный
    (204, 77, 255),   # Фиолетовый
]

BG_COLOR = (30, 30, 35)
PANEL_COLOR = (20, 20, 24)
BTN_COLOR = (60, 65, 75)
TEXT_COLOR = (255, 255, 255)


# Процедурная генерация 8-битных звуков (аналог make_sound из Godot)
def make_sound(notes, is_square, volume):
    sample_rate = 44100
    samples = array.array("h")
    for freq, dur in notes:
        num_samples = int(sample_rate * dur)
        for i in range(num_samples):
            t = i / sample_rate
            val = 0.0
            if freq > 0.0:
                s = math.sin(2.0 * math.pi * freq * t)
                val = (1.0 if s >= 0.0 else -1.0) if is_square else s
            fade = min(1.0, (num_samples - i) / (sample_rate * 0.015))
            sample = int(max(-1.0, min(1.0, val * volume * fade)) * 32767)
            samples.append(sample)
    return pygame.mixer.Sound(buffer=samples)


spark_sound = make_sound([(600.0, 0.04), (950.0, 0.06)], True, 0.25)
win_sound = make_sound([(523.0, 0.1), (659.0, 0.1), (784.0, 0.1), (1046.0, 0.25)], False, 0.35)
bgm_sound = make_sound([
    (261.0, 0.25), (329.0, 0.25), (392.0, 0.25), (329.0, 0.25),
    (293.0, 0.25), (349.0, 0.25), (440.0, 0.25), (349.0, 0.25),
], False, 0.15)

# Состояние игры
level = 1
is_playing = False
in_menu = True
current_wire_count = 4

left_nodes = []
right_nodes = []
connections = {}
active_left = -1
current_touch = (0, 0)

level_text = "Уровень: 1"
status_text = "Соедини провода по цветам"
win_timer = 0  # Таймер перехода на следующий уровень


def update_positions(w, h):
    if not left_nodes:
        return
    top_y = h * 0.16
    bot_y = h * 0.84
    step_y = (bot_y - top_y) / max(1, current_wire_count - 1)
    for i in range(current_wire_count):
        y = top_y + step_y * i
        left_nodes[i]["pos"] = (w * 0.15, y)
        right_nodes[i]["pos"] = (w * 0.85, y)


def reset_game():
    global current_wire_count, level_text, status_text, active_left
    connections.clear()
    active_left = -1
    level_text = f"Уровень: {level}"

    if level >= 5:
        current_wire_count = 5
        status_text = "Новый провод! Соедини все 5"
    else:
        current_wire_count = 4
        status_text = "Соедини провода по цветам"

    left_colors = list(range(current_wire_count))
    right_colors = list(range(current_wire_count))
    while right_colors == left_colors:
        random.shuffle(right_colors)

    left_nodes.clear()
    right_nodes.clear()
    for i in range(current_wire_count):
        left_nodes.append({"pos": (0, 0), "color_id": left_colors[i]})
        right_nodes.append({"pos": (0, 0), "color_id": right_colors[i]})

    w, h = screen.get_size()
    update_positions(w, h)


def start_game():
    global in_menu, is_playing, level
    in_menu = False
    is_playing = True
    level = 1
    bgm_sound.play(loops=-1)
    reset_game()


def get_start_btn_rect(w, h):
    btn_w, btn_h = w * 0.36, h * 0.16
    x = (w - btn_w) * 0.5
    y = (h - btn_h) * 0.5 + h * 0.08
    return pygame.Rect(x, y, btn_w, btn_h)


def dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


running = True
while running:
    dt = clock.tick(60)
    w, h = screen.get_size()
    base = min(w, h)
    radius = max(24.0, base * 0.055)
    touch_radius = radius * 1.9
    wire_w = max(8, int(base * 0.02))

    # Обработка задержки после победы (аналог await create_timer(1.2))
    if win_timer > 0:
        win_timer -= dt
        if win_timer <= 0:
            win_timer = 0
            level += 1
            is_playing = True
            reset_game()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.VIDEORESIZE:
            update_positions(event.w, event.h)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if in_menu:
                if get_start_btn_rect(w, h).collidepoint(pos):
                    start_game()
            elif is_playing:
                for i, node in enumerate(left_nodes):
                    if i not in connections and dist(pos, node["pos"]) < touch_radius:
                        active_left = i
                        current_touch = pos
                        break

        elif event.type == pygame.MOUSEMOTION:
            if is_playing and active_left != -1:
                current_touch = event.pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if is_playing and active_left != -1:
                pos = event.pos
                l_node = left_nodes[active_left]
                for j, r_node in enumerate(right_nodes):
                    if dist(pos, r_node["pos"]) < touch_radius:
                        if l_node["color_id"] == r_node["color_id"]:
                            connections[active_left] = j
                            spark_sound.play()
                            break
                active_left = -1

                if len(connections) == current_wire_count:
                    status_text = "Уровень пройден!"
                    win_sound.play()
                    is_playing = False
                    win_timer = 1200  # 1.2 секунды

    # Отрисовка
    screen.fill(BG_COLOR)

    if not in_menu:
        # Соединённые провода
        for l_idx, r_idx in connections.items():
            l_node = left_nodes[l_idx]
            r_node = right_nodes[r_idx]
            pygame.draw.line(screen, COLORS[l_node["color_id"]], l_node["pos"], r_node["pos"], wire_w)

        # Тянущийся провод
        if active_left != -1:
            l_node = left_nodes[active_left]
            pygame.draw.line(screen, COLORS[l_node["color_id"]], l_node["pos"], current_touch, wire_w)

        # Контакты (круги)
        for node in left_nodes:
            pygame.draw.circle(screen, COLORS[node["color_id"]], (int(node["pos"][0]), int(node["pos"][1])), int(radius))
        for node in right_nodes:
            pygame.draw.circle(screen, COLORS[node["color_id"]], (int(node["pos"][0]), int(node["pos"][1])), int(radius))

    # Текст уровня и статуса
    lvl_font = pygame.font.SysFont("arial", max(16, int(base * 0.06)), bold=True)
    lvl_surf = lvl_font.render(level_text, True, TEXT_COLOR)
    screen.blit(lvl_surf, lvl_surf.get_rect(center=(w * 0.5, h * 0.07)))

    st_font = pygame.font.SysFont("arial", max(14, int(base * 0.045)))
    st_surf = st_font.render(status_text, True, TEXT_COLOR)
    screen.blit(st_surf, st_surf.get_rect(center=(w * 0.5, h * 0.93)))

    # Главное меню
    if in_menu:
        screen.fill(PANEL_COLOR)
        title_font = pygame.font.SysFont("arial", max(24, int(base * 0.11)), bold=True)
        title_surf = title_font.render("ПРОВОДА", True, TEXT_COLOR)
        screen.blit(title_surf, title_surf.get_rect(center=(w * 0.5, h * 0.35)))

        btn = get_start_btn_rect(w, h)
        pygame.draw.rect(screen, BTN_COLOR, btn, border_radius=12)
        btn_font = pygame.font.SysFont("arial", max(20, int(base * 0.07)), bold=True)
        btn_surf = btn_font.render("СТАРТ", True, TEXT_COLOR)
        screen.blit(btn_surf, btn_surf.get_rect(center=btn.center))

    pygame.display.flip()

pygame.quit()

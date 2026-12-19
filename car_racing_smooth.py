import os
import random
import sys
import pygame

pygame.init()

# A slightly larger render size gives the cars and road more room.
WIDTH, HEIGHT = 480, 720
FPS_LIMIT = 120
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.DOUBLEBUF)
pygame.display.set_caption("Smooth Car Racing")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24, bold=True)
big_font = pygame.font.SysFont("arial", 48, bold=True)

WHITE = (245, 245, 245)
RED = (220, 48, 48)
BLUE = (40, 130, 245)
ROAD = (48, 50, 55)
GRASS = (35, 125, 55)
GRASS_ALT = (31, 113, 49)
YELLOW = (245, 205, 65)

CAR_W, CAR_H = 44, 76
PLAYER_SPEED = 300.0             # pixels / second
NUM_ENEMIES = 3
START_ENEMY_SPEED = 250.0        # pixels / second
SPEED_STEP = 12.0                # pixels / second per point

ROAD_WIDTH = 270
ROAD_X = WIDTH // 2 - ROAD_WIDTH // 2
LANE_MARK_H, LANE_MARK_GAP = 42, 34
LANE_SCROLL_SPEED = 300.0
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.txt")


def load_high_score():
    try:
        with open(HIGHSCORE_FILE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_high_score(value):
    try:
        with open(HIGHSCORE_FILE, "w") as f:
            f.write(str(value))
    except OSError:
        pass


def draw_text(text, x, y, color=WHITE, fnt=font, center=False):
    img = fnt.render(text, True, color)
    rect = img.get_rect()
    rect.center = (x, y) if center else rect.topleft
    if not center:
        rect.topleft = (x, y)
    screen.blit(img, rect)


def spawn_enemy(existing):
    for _ in range(40):
        x = random.randint(ROAD_X + 16, ROAD_X + ROAD_WIDTH - CAR_W - 16)
        y = -CAR_H - random.randint(30, 260)
        rect = pygame.Rect(x, y, CAR_W, CAR_H)
        if not any(rect.inflate(24, 135).colliderect(e) for e in existing):
            return rect
    return pygame.Rect(ROAD_X + ROAD_WIDTH // 2 - CAR_W // 2, -CAR_H - 100, CAR_W, CAR_H)


def new_game():
    player = pygame.Rect(WIDTH // 2 - CAR_W // 2, HEIGHT - CAR_H - 35, CAR_W, CAR_H)
    enemies = []
    for _ in range(NUM_ENEMIES):
        enemies.append(spawn_enemy(enemies))
    return player, enemies, START_ENEMY_SPEED, 0


def draw_car(rect, color, is_player=False):
    # Small, inexpensive shapes: smoother-looking cars without costly assets.
    x, y = rect.x, rect.y
    shadow = pygame.Rect(x + 3, y + 5, CAR_W, CAR_H)
    pygame.draw.rect(screen, (20, 20, 20), shadow, border_radius=10)

    # Wheels
    wheel = (18, 18, 20)
    pygame.draw.rect(screen, wheel, (x - 3, y + 13, 8, 18), border_radius=3)
    pygame.draw.rect(screen, wheel, (x + CAR_W - 5, y + 13, 8, 18), border_radius=3)
    pygame.draw.rect(screen, wheel, (x - 3, y + 48, 8, 18), border_radius=3)
    pygame.draw.rect(screen, wheel, (x + CAR_W - 5, y + 48, 8, 18), border_radius=3)

    pygame.draw.rect(screen, color, rect, border_radius=9)
    # Hood and cabin
    pygame.draw.rect(screen, tuple(min(255, c + 28) for c in color),
                     (x + 6, y + 5, CAR_W - 12, 18), border_radius=5)
    glass = (115, 180, 205) if is_player else (75, 115, 135)
    pygame.draw.rect(screen, glass, (x + 7, y + 25, CAR_W - 14, 19), border_radius=4)
    pygame.draw.rect(screen, (30, 40, 45), (x + 8, y + 47, CAR_W - 16, 13), border_radius=3)
    # Headlights / tail lights
    light = (255, 245, 180) if is_player else (255, 90, 75)
    pygame.draw.rect(screen, light, (x + 5, y + 3, 8, 4), border_radius=2)
    pygame.draw.rect(screen, light, (x + CAR_W - 13, y + 3, 8, 4), border_radius=2)


def draw_road(lane_offset):
    screen.fill(GRASS)
    # Alternating roadside strips add motion cues at very low render cost.
    stripe_h = 70
    offset = int(lane_offset * 0.7) % (stripe_h * 2)
    for y in range(-stripe_h * 2, HEIGHT + stripe_h, stripe_h * 2):
        pygame.draw.rect(screen, GRASS_ALT, (0, y + offset, ROAD_X, stripe_h))
        pygame.draw.rect(screen, GRASS_ALT, (ROAD_X + ROAD_WIDTH, y + offset,
                                             WIDTH - ROAD_X - ROAD_WIDTH, stripe_h))

    pygame.draw.rect(screen, ROAD, (ROAD_X, 0, ROAD_WIDTH, HEIGHT))
    # Road shoulders and edge lines
    pygame.draw.rect(screen, (220, 220, 210), (ROAD_X + 5, 0, 4, HEIGHT))
    pygame.draw.rect(screen, (220, 220, 210), (ROAD_X + ROAD_WIDTH - 9, 0, 4, HEIGHT))
    dash = LANE_MARK_H + LANE_MARK_GAP
    for y in range(-dash, HEIGHT + dash, dash):
        pygame.draw.rect(screen, (235, 235, 225),
                         (WIDTH // 2 - 4, y + int(lane_offset), 8, LANE_MARK_H),
                         border_radius=3)


def main():
    high_score = load_high_score()
    player, enemies, enemy_speed, score = new_game()
    player_x = float(player.x)
    enemy_y = [float(e.y) for e in enemies]
    lane_offset = 0.0
    game_over = False
    running = True

    while running:
        # Delta-time movement keeps game speed consistent across different FPS.
        dt = min(clock.tick(FPS_LIMIT) / 1000.0, 0.033)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif game_over and event.key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                    player, enemies, enemy_speed, score = new_game()
                    player_x = float(player.x)
                    enemy_y = [float(e.y) for e in enemies]
                    game_over = False

        if not game_over:
            keys = pygame.key.get_pressed()
            direction = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
            player_x += direction * PLAYER_SPEED * dt
            player_x = max(ROAD_X + 12, min(ROAD_X + ROAD_WIDTH - CAR_W - 12, player_x))
            player.x = round(player_x)

            lane_offset = (lane_offset + LANE_SCROLL_SPEED * dt) % (LANE_MARK_H + LANE_MARK_GAP)

            for i, enemy in enumerate(enemies):
                enemy_y[i] += enemy_speed * dt
                enemy.y = round(enemy_y[i])
                if enemy.top > HEIGHT:
                    others = enemies[:i] + enemies[i + 1:]
                    enemies[i] = spawn_enemy(others)
                    enemy_y[i] = float(enemies[i].y)
                    score += 1
                    enemy_speed += SPEED_STEP

            # Slightly forgiving collision boxes make controls feel fair.
            player_hitbox = player.inflate(-10, -12)
            if any(player_hitbox.colliderect(e.inflate(-8, -10)) for e in enemies):
                game_over = True
                if score > high_score:
                    high_score = score
                    save_high_score(high_score)

        draw_road(lane_offset)
        draw_car(player, BLUE, True)
        for enemy in enemies:
            draw_car(enemy, RED)

        # HUD panel
        pygame.draw.rect(screen, (20, 25, 30), (12, 12, 145, 62), border_radius=9)
        draw_text(f"Score: {score}", 22, 18)
        draw_text(f"Best: {high_score}", 22, 44)

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 165))
            screen.blit(overlay, (0, 0))
            draw_text("CRASH!", WIDTH // 2, HEIGHT // 2 - 55, fnt=big_font, center=True)
            draw_text(f"Score: {score}   Best: {high_score}", WIDTH // 2,
                      HEIGHT // 2, center=True)
            draw_text("R / ENTER = restart", WIDTH // 2, HEIGHT // 2 + 42, center=True)
            draw_text("Q = quit", WIDTH // 2, HEIGHT // 2 + 76, center=True)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

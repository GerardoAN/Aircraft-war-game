# Python网课学习 - 飞机大战
import pygame
import time
import random
import math
from pygame.locals import *

pygame.init()

SCREEN_WIDTH = 400
SCREEN_HEIGHT = 800

hero_x = 150
hero_y = 600
hero_width = 80
hero_height = 100

enemies = []
killed_count = 0
next_drop_kill = 8

weapon_boxes = []
weapon_box_size = 40

WEAPON_MACHINEGUN = "机枪"
WEAPON_LASER = "激光"
WEAPON_MISSILE = "导弹"

available_weapons = [WEAPON_MACHINEGUN]
current_weapon_index = 0
weapon_switch_animation = 0
weapon_switch_duration = 0.5
last_switch_time = 0

machinegun_bullets = []
machinegun_fire_rate = 0.2
last_machinegun_fire = 0

laser_active = False
laser_beam = None
laser_hold_start = 0

missiles = []
missile_fire_rate = 1.2
last_missile_fire = 0

space_pressed = False


class Enemy:
    def __init__(self):
        self.width = 100
        self.height = 80
        self.x = random.randint(0, SCREEN_WIDTH - self.width)
        self.y = 10
        self.life = 3
        self.max_life = 3
        self.direction = "LEFT" if random.random() > 0.5 else "RIGHT"
        self.dead = False
        self.explosion_frame = 0
        self.explosion_complete = False
    
    def update(self):
        if not self.dead:
            if self.x >= SCREEN_WIDTH - self.width:
                self.direction = "LEFT"
            elif self.x <= 0:
                self.direction = "RIGHT"
            if self.direction == "LEFT":
                self.x -= 2
            elif self.direction == "RIGHT":
                self.x += 2
        else:
            self.explosion_frame += 0.15
            if self.explosion_frame >= 8:
                self.explosion_complete = True


class WeaponBox:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 2


class Missile:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 5
        self.width = 12
        self.height = 20
        self.damage = 3
        self.angle = -90


class LaserBeam:
    def __init__(self, x):
        self.x = x
        self.width = 10
        self.damage_per_frame = 0.08


def draw_hero(screen, x, y, scale=1.0):
    w = int(hero_width * scale)
    h = int(hero_height * scale)
    offset_x = (hero_width - w) // 2
    offset_y = (hero_height - h) // 2
    
    draw_x = x + offset_x
    draw_y = y + offset_y
    
    pygame.draw.polygon(screen, (100, 150, 255), [
        (draw_x + w // 2, draw_y),
        (draw_x + w // 4, draw_y + h // 3),
        (draw_x, draw_y + h // 2),
        (draw_x + w // 5, draw_y + h),
        (draw_x + w * 2 // 5, draw_y + h * 2 // 3),
        (draw_x + w * 3 // 5, draw_y + h * 2 // 3),
        (draw_x + w * 4 // 5, draw_y + h),
        (draw_x + w, draw_y + h // 2),
        (draw_x + w * 3 // 4, draw_y + h // 3),
    ])
    
    pygame.draw.polygon(screen, (150, 180, 255), [
        (draw_x + w // 2, draw_y + h // 6),
        (draw_x + w // 3, draw_y + h // 4),
        (draw_x + w // 2, draw_y + h // 3),
        (draw_x + w * 2 // 3, draw_y + h // 4),
    ])
    
    pygame.draw.ellipse(screen, (255, 200, 100), 
                        (draw_x + w // 4, draw_y + h - 15, w // 6, 15))
    pygame.draw.ellipse(screen, (255, 200, 100), 
                        (draw_x + w * 7 // 12, draw_y + h - 15, w // 6, 15))


def draw_enemy(screen, enemy):
    if not enemy.dead:
        w = enemy.width
        h = enemy.height
        x = enemy.x
        y = enemy.y
        
        pygame.draw.polygon(screen, (255, 80, 80), [
            (x + w // 2, y + h),
            (x + w // 4, y + h * 2 // 3),
            (x, y + h // 2),
            (x + w // 5, y),
            (x + w * 2 // 5, y + h // 3),
            (x + w * 3 // 5, y + h // 3),
            (x + w * 4 // 5, y),
            (x + w, y + h // 2),
            (x + w * 3 // 4, y + h * 2 // 3),
        ])
        
        pygame.draw.circle(screen, (255, 255, 100), 
                          (x + w // 2, y + h // 2), 15)
        
        life_ratio = enemy.life / enemy.max_life
        bar_width = w
        bar_height = 6
        pygame.draw.rect(screen, (80, 80, 80), 
                        (x, y - 15, bar_width, bar_height))
        pygame.draw.rect(screen, (255, 100, 100), 
                        (x, y - 15, int(bar_width * life_ratio), bar_height))
    else:
        frame = int(enemy.explosion_frame)
        x = enemy.x + enemy.width // 2
        y = enemy.y + enemy.height // 2
        
        colors = [(255, 100, 50), (255, 200, 50), (255, 255, 100)]
        
        for i in range(min(frame + 1, 5)):
            radius = 15 + i * 8 + int(enemy.explosion_frame * 3)
            alpha = max(0, 255 - i * 50)
            color = colors[i % len(colors)]
            pygame.draw.circle(screen, color, (x, y), radius, max(1, 8 - i))


def draw_machinegun_bullet(screen, x, y):
    pygame.draw.ellipse(screen, (255, 255, 100), (x, y, 8, 16))
    pygame.draw.ellipse(screen, (255, 200, 50), (x + 1, y + 2, 6, 12))


def draw_weapon_box(screen, x, y):
    pygame.draw.rect(screen, (255, 215, 0), (x, y, weapon_box_size, weapon_box_size))
    pygame.draw.rect(screen, (200, 150, 0), (x, y, weapon_box_size, weapon_box_size), 3)
    
    font = pygame.font.Font(None, 36)
    text = font.render("W", True, (139, 69, 19))
    text_rect = text.get_rect(center=(x + weapon_box_size // 2, y + weapon_box_size // 2))
    screen.blit(text, text_rect)


def draw_laser(screen, x, y, width):
    if y > 0:
        color = (255, 50, 50)
        pygame.draw.rect(screen, color, (x, 0, width, y))
        
        glow_color = (255, 100, 100)
        pygame.draw.rect(screen, glow_color, (x - 3, 0, width + 6, y), 2)
        pygame.draw.rect(screen, (255, 150, 150), (x - 1, 0, width + 2, y), 1)


def draw_missile(screen, missile):
    x = missile.x
    y = missile.y
    
    pygame.draw.polygon(screen, (255, 120, 30), [
        (x + 6, y),
        (x, y + 8),
        (x, y + 16),
        (x + 12, y + 16),
        (x + 12, y + 8)
    ])
    
    pygame.draw.polygon(screen, (255, 220, 50), [
        (x + 6, y + 2),
        (x + 2, y + 10),
        (x + 10, y + 10)
    ])
    
    pygame.draw.polygon(screen, (255, 80, 0), [
        (x + 3, y + 16),
        (x + 6, y + 24),
        (x + 9, y + 16)
    ])
    pygame.draw.polygon(screen, (255, 200, 0), [
        (x + 4, y + 16),
        (x + 6, y + 21),
        (x + 8, y + 16)
    ])


def draw_weapon_ui(screen):
    global current_weapon_index, available_weapons, weapon_switch_animation
    
    current_weapon = available_weapons[current_weapon_index]
    
    s = pygame.Surface((160, 60), pygame.SRCALPHA)
    s.fill((50, 50, 50, 180))
    screen.blit(s, (10, 10))
    pygame.draw.rect(screen, (200, 200, 200), (10, 10, 160, 60), 2)
    
    font = pygame.font.Font(None, 24)
    label = font.render("当前武器:", True, (200, 200, 200))
    screen.blit(label, (20, 18))
    
    weapon_color = (255, 255, 0)
    if current_weapon == WEAPON_LASER:
        weapon_color = (255, 100, 100)
    elif current_weapon == WEAPON_MISSILE:
        weapon_color = (255, 150, 50)
    
    weapon_font = pygame.font.Font(None, 28)
    weapon_text = weapon_font.render(current_weapon, True, weapon_color)
    screen.blit(weapon_text, (20, 42))
    
    if len(available_weapons) > 1:
        switch_hint = pygame.font.Font(None, 18).render("按 Q 切换武器", True, (150, 150, 150))
        screen.blit(switch_hint, (20, 75))


def get_nearest_enemy(from_x, from_y):
    global enemies
    
    nearest = None
    min_dist = float('inf')
    
    for enemy in enemies:
        if not enemy.dead and not enemy.explosion_complete:
            enemy_center_x = enemy.x + enemy.width // 2
            enemy_center_y = enemy.y + enemy.height // 2
            
            dist = math.sqrt((enemy_center_x - from_x) ** 2 + (enemy_center_y - from_y) ** 2)
            
            if dist < min_dist:
                min_dist = dist
                nearest = enemy
    
    return nearest


def track_missile(missile):
    nearest = get_nearest_enemy(missile.x + missile.width // 2, missile.y)
    
    if nearest:
        target_x = nearest.x + nearest.width // 2
        target_y = nearest.y + nearest.height // 2
        
        dx = target_x - missile.x
        dy = target_y - missile.y
        
        dist = math.sqrt(dx * dx + dy * dy)
        
        if dist > 0:
            move_x = (dx / dist) * missile.speed
            move_y = (dy / dist) * missile.speed
            
            missile.x += move_x
            missile.y += move_y
            return
    
    missile.y -= missile.speed


def hero_plane(screen, current_time):
    global hero_x, hero_y, machinegun_bullets, laser_active, laser_beam
    global missiles, space_pressed, current_weapon_index, available_weapons
    global last_machinegun_fire, last_missile_fire, weapon_switch_animation
    global last_switch_time
    
    draw_scale = 1.0
    if weapon_switch_animation > 0:
        progress = (current_time - last_switch_time) / weapon_switch_duration
        if progress < 1:
            draw_scale = 1.0 + 0.12 * math.sin(progress * math.pi * 3)
        else:
            weapon_switch_animation = 0
    
    current_weapon = available_weapons[current_weapon_index]
    
    for event in pygame.event.get():
        if event == QUIT:
            pygame.quit()
            exit()
        elif event.type == KEYDOWN:
            if event.key == K_UP:
                hero_y -= 25
            if event.key == K_DOWN:
                hero_y += 25
            if event.key == K_LEFT:
                hero_x -= 25
            if event.key == K_RIGHT:
                hero_x += 25
            if event.key == K_SPACE:
                space_pressed = True
            if event.key == K_q:
                if len(available_weapons) > 1:
                    current_weapon_index = (current_weapon_index + 1) % len(available_weapons)
                    last_switch_time = current_time
                    weapon_switch_animation = 1
        elif event.type == KEYUP:
            if event.key == K_SPACE:
                space_pressed = False
                laser_active = False
                laser_beam = None
    
    hero_x = max(0, min(hero_x, SCREEN_WIDTH - hero_width))
    hero_y = max(0, min(hero_y, SCREEN_HEIGHT - hero_height))
    
    if space_pressed:
        if current_weapon == WEAPON_MACHINEGUN:
            if current_time - last_machinegun_fire >= machinegun_fire_rate:
                machinegun_bullets.append({"x": hero_x + 15, "y": hero_y - 10})
                machinegun_bullets.append({"x": hero_x + 35, "y": hero_y - 10})
                machinegun_bullets.append({"x": hero_x + 55, "y": hero_y - 10})
                last_machinegun_fire = current_time
        
        elif current_weapon == WEAPON_LASER:
            if not laser_active:
                laser_active = True
            laser_beam = LaserBeam(hero_x + hero_width // 2 - 5)
        
        elif current_weapon == WEAPON_MISSILE:
            if current_time - last_missile_fire >= missile_fire_rate:
                missiles.append(Missile(hero_x + hero_width // 2 - 6, hero_y - 15))
                last_missile_fire = current_time
    
    draw_hero(screen, hero_x, hero_y, draw_scale)
    
    for i in machinegun_bullets[:]:
        draw_machinegun_bullet(screen, i["x"], i["y"])
        i["y"] -= 12
        if i["y"] < -20:
            machinegun_bullets.remove(i)
    
    if laser_active and laser_beam:
        draw_laser(screen, laser_beam.x, hero_y, laser_beam.width)
    
    for missile in missiles[:]:
        track_missile(missile)
        draw_missile(screen, missile)
        
        if missile.y < -30 or missile.y > SCREEN_HEIGHT + 50 or \
           missile.x < -30 or missile.x > SCREEN_WIDTH + 30:
            missiles.remove(missile)


def check_collision(x1, y1, w1, h1, x2, y2, w2, h2):
    return (x1 < x2 + w2 and x1 + w1 > x2 and
            y1 < y2 + h2 and y1 + h1 > y2)


def enemy_plane(screen, current_time):
    global enemies, killed_count, next_drop_kill, weapon_boxes
    global machinegun_bullets, laser_beam, missiles
    
    if len(enemies) < 3:
        if random.random() < 0.015:
            enemies.append(Enemy())
    
    for enemy in enemies[:]:
        enemy.update()
        
        if enemy.explosion_complete:
            enemies.remove(enemy)
            continue
        
        if not enemy.dead:
            for bullet in machinegun_bullets[:]:
                if check_collision(bullet["x"], bullet["y"], 8, 16,
                                   enemy.x, enemy.y, enemy.width, enemy.height):
                    enemy.life -= 1
                    machinegun_bullets.remove(bullet)
                    if enemy.life <= 0:
                        enemy.dead = True
                        killed_count += 1
                        
                        if killed_count >= next_drop_kill:
                            weapon_boxes.append(WeaponBox(
                                enemy.x + enemy.width // 2 - weapon_box_size // 2,
                                enemy.y + enemy.height // 2
                            ))
                            next_drop_kill += 8
            
            if laser_beam and laser_active:
                if check_collision(laser_beam.x, 0, laser_beam.width, hero_y,
                                   enemy.x, enemy.y, enemy.width, enemy.height):
                    enemy.life -= laser_beam.damage_per_frame
                    if enemy.life <= 0:
                        enemy.dead = True
                        killed_count += 1
                        
                        if killed_count >= next_drop_kill:
                            weapon_boxes.append(WeaponBox(
                                enemy.x + enemy.width // 2 - weapon_box_size // 2,
                                enemy.y + enemy.height // 2
                            ))
                            next_drop_kill += 8
            
            for missile in missiles[:]:
                if check_collision(missile.x, missile.y, missile.width, missile.height,
                                   enemy.x, enemy.y, enemy.width, enemy.height):
                    enemy.life -= missile.damage
                    missiles.remove(missile)
                    if enemy.life <= 0:
                        enemy.dead = True
                        killed_count += 1
                        
                        if killed_count >= next_drop_kill:
                            weapon_boxes.append(WeaponBox(
                                enemy.x + enemy.width // 2 - weapon_box_size // 2,
                                enemy.y + enemy.height // 2
                            ))
                            next_drop_kill += 8
        
        draw_enemy(screen, enemy)


def update_weapon_boxes(screen):
    global weapon_boxes, hero_x, hero_y
    global available_weapons, current_weapon_index, WEAPON_LASER, WEAPON_MISSILE
    
    for box in weapon_boxes[:]:
        box.y += box.speed
        
        draw_weapon_box(screen, box.x, box.y)
        
        if check_collision(box.x, box.y, weapon_box_size, weapon_box_size,
                           hero_x, hero_y, hero_width, hero_height):
            weapon_boxes.remove(box)
            
            if WEAPON_LASER not in available_weapons:
                available_weapons.append(WEAPON_LASER)
            elif WEAPON_MISSILE not in available_weapons:
                available_weapons.append(WEAPON_MISSILE)
            else:
                pass
        
        if box.y > SCREEN_HEIGHT + 50:
            weapon_boxes.remove(box)


def draw_kill_counter(screen):
    global killed_count, next_drop_kill
    
    font = pygame.font.Font(None, 24)
    text = font.render(f"击落: {killed_count}  下一个道具: {max(0, next_drop_kill - killed_count)}", 
                      True, (200, 200, 200))
    screen.blit(text, (10, 100))


def draw_background(screen):
    gradient = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    for y in range(SCREEN_HEIGHT):
        intensity = 20 + int(y * 15 / SCREEN_HEIGHT)
        pygame.draw.line(gradient, (intensity, intensity, intensity + 10), 
                        (0, y), (SCREEN_WIDTH, y))
    screen.blit(gradient, (0, 0))
    
    for _ in range(30):
        x = random.randint(0, SCREEN_WIDTH)
        y = random.randint(0, SCREEN_HEIGHT)
        size = random.randint(1, 3)
        brightness = random.randint(100, 200)
        pygame.draw.circle(screen, (brightness, brightness, brightness), (x, y), size)


def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)
    pygame.display.set_caption("飞机大战")
    
    clock = pygame.time.Clock()
    
    while True:
        current_time = time.time()
        
        draw_background(screen)
        
        update_weapon_boxes(screen)
        
        hero_plane(screen, current_time)
        enemy_plane(screen, current_time)
        
        draw_weapon_ui(screen)
        draw_kill_counter(screen)
        
        pygame.display.update()
        clock.tick(60)


if __name__ == "__main__":
    main()

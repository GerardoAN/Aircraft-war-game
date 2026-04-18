import pygame
import random
import math
import os

pygame.init()
pygame.mixer.init()

SCREEN_WIDTH = 400
SCREEN_HEIGHT = 800
 
STATE_MENU = 0
STATE_PLAYING = 1
STATE_PAUSED = 2
STATE_GAME_OVER = 3

WEAPON_SINGLE = "单发"
WEAPON_DOUBLE = "双发"
WEAPON_SPREAD = "散射"


class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
    
    def play(self, name):
        if not self.enabled:
            return
        if name in self.sounds:
            try:
                self.sounds[name].play()
            except:
                pass
    
    def create_beep(self, frequency=800, duration=0.1, volume=0.3):
        try:
            sample_rate = 44100
            n_samples = int(round(duration * sample_rate))
            buf = bytearray()
            for i in range(n_samples):
                t = i / sample_rate
                val = int(32767 * math.sin(2 * math.pi * frequency * t))
                buf.extend(val.to_bytes(2, byteorder='little', signed=True))
            sound = pygame.mixer.Sound(buffer=bytes(buf))
            sound.set_volume(volume)
            return sound
        except:
            return None
    
    def init_default_sounds(self):
        self.sounds['switch'] = self.create_beep(1200, 0.05, 0.2)
        self.sounds['levelup'] = self.create_beep(1000, 0.15, 0.3)
        self.sounds['explosion'] = self.create_beep(150, 0.2, 0.4)
        self.sounds['hit'] = self.create_beep(200, 0.1, 0.3)
        self.sounds['shoot'] = self.create_beep(600, 0.03, 0.1)


class FontManager:
    def __init__(self):
        self.fonts = {}
        self.font_paths = [
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/arial.ttf",
        ]
        self.font_path = None
        
        for path in self.font_paths:
            if os.path.exists(path):
                self.font_path = path
                break
    
    def get_font(self, size, bold=False):
        key = (size, bold)
        if key in self.fonts:
            return self.fonts[key]
        
        try:
            if self.font_path:
                font = pygame.font.Font(self.font_path, size)
            else:
                font = pygame.font.Font(None, size)
        except:
            font = pygame.font.Font(None, size)
        
        self.fonts[key] = font
        return font


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("飞机大战")
        self.clock = pygame.time.Clock()
        
        self.font_manager = FontManager()
        self.sound_manager = SoundManager()
        self.sound_manager.init_default_sounds()
        
        self.state = STATE_MENU
        self.running = True
        
        self.init_game_vars()
    
    def init_game_vars(self):
        self.hero = Hero()
        self.enemies = []
        self.player_bullets = []
        self.enemy_bullets = []
        self.explosions = []
        
        self.score = 0
        self.level = 1
        self.next_level_score = 500
        self.levelup_message = None
        self.levelup_timer = 0
        
        self.weapons = [WEAPON_SINGLE]
        self.current_weapon_index = 0
        self.weapon_level = 1
        
        self.min_enemies = 5
        self.max_enemies = 8
        
        self.mouse_pos = (0, 0)
    
    def get_font(self, size, bold=False):
        return self.font_manager.get_font(size, bold)
    
    def draw_text(self, text, x, y, size=24, color=(255, 255, 255), bold=False, center=False):
        font = self.get_font(size, bold)
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        if center:
            text_rect.center = (x, y)
        else:
            text_rect.topleft = (x, y)
        self.screen.blit(text_surface, text_rect)
        return text_rect
    
    def draw_button(self, text, x, y, width, height, mouse_pos, 
                   normal_color=(50, 50, 80), hover_color=(80, 80, 120),
                   text_color=(255, 255, 255), border_color=(200, 200, 200)):
        rect = pygame.Rect(x, y, width, height)
        
        if rect.collidepoint(mouse_pos):
            pygame.draw.rect(self.screen, hover_color, rect)
            current_text_color = (255, 255, 0)
        else:
            pygame.draw.rect(self.screen, normal_color, rect)
            current_text_color = text_color
        
        pygame.draw.rect(self.screen, border_color, rect, 2)
        
        font = self.get_font(28)
        text_surface = font.render(text, True, current_text_color)
        text_rect = text_surface.get_rect(center=rect.center)
        self.screen.blit(text_surface, text_rect)
        
        return rect
    
    def check_button_click(self, rect, mouse_pos, mouse_click):
        return rect.collidepoint(mouse_pos) and mouse_click
    
    def spawn_enemies(self):
        target_count = random.randint(self.min_enemies, self.max_enemies)
        while len(self.enemies) < target_count:
            enemy = Enemy()
            enemy.x = random.randint(0, SCREEN_WIDTH - enemy.width)
            enemy.y = random.randint(-200, -50)
            self.enemies.append(enemy)
    
    def update_levelup(self, current_time):
        if self.score >= self.next_level_score:
            self.level += 1
            self.next_level_score += 500 * self.level
            self.weapon_level = min(3, self.weapon_level + 1)
            self.levelup_message = f"Level Up! 等级 {self.level}"
            self.levelup_timer = current_time
            self.sound_manager.play('levelup')
        
        if self.levelup_message and current_time - self.levelup_timer < 2.0:
            alpha = int(255 * (1 - (current_time - self.levelup_timer) / 2.0))
            s = pygame.Surface((SCREEN_WIDTH, 80), pygame.SRCALPHA)
            font = self.get_font(36, bold=True)
            text = font.render(self.levelup_message, True, (255, 255, 0, alpha))
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, 40))
            s.blit(text, text_rect)
            self.screen.blit(s, (0, SCREEN_HEIGHT // 2 - 40))
    
    def draw_background(self):
        gradient = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            intensity = 15 + int(y * 10 / SCREEN_HEIGHT)
            pygame.draw.line(gradient, (intensity, intensity, intensity + 10), 
                            (0, y), (SCREEN_WIDTH, y))
        self.screen.blit(gradient, (0, 0))
        
        star_seed = int(pygame.time.get_ticks() / 50)
        for i in range(40):
            random.seed(star_seed + i)
            x = random.randint(0, SCREEN_WIDTH)
            y = (random.randint(0, SCREEN_HEIGHT) + int(pygame.time.get_ticks() / 30)) % SCREEN_HEIGHT
            size = random.randint(1, 3)
            brightness = random.randint(80, 200)
            pygame.draw.circle(self.screen, (brightness, brightness, brightness), (x, y), size)
    
    def draw_ui(self):
        self.draw_text(f"得分: {self.score}", 15, 15, 24, (255, 255, 255))
        
        self.draw_text(f"等级: {self.level}", 15, 45, 20, (200, 200, 100))
        
        for i in range(self.hero.lives):
            self.draw_heart(SCREEN_WIDTH - 40 - i * 35, 15, 25, (255, 50, 50))
        
        current_weapon = self.weapons[self.current_weapon_index]
        weapon_box = pygame.Rect(SCREEN_WIDTH - 120, SCREEN_HEIGHT - 70, 110, 60)
        pygame.draw.rect(self.screen, (30, 30, 50, 180), weapon_box)
        pygame.draw.rect(self.screen, (100, 100, 150), weapon_box, 2)
        
        weapon_color = (255, 255, 100)
        if current_weapon == WEAPON_DOUBLE:
            weapon_color = (100, 255, 100)
        elif current_weapon == WEAPON_SPREAD:
            weapon_color = (100, 150, 255)
        
        self.draw_weapon_icon(current_weapon, SCREEN_WIDTH - 100, SCREEN_HEIGHT - 55)
        self.draw_text(current_weapon, SCREEN_WIDTH - 70, SCREEN_HEIGHT - 50, 20, weapon_color)
        
        if len(self.weapons) > 1:
            self.draw_text("按Q切换", SCREEN_WIDTH - 110, SCREEN_HEIGHT - 25, 16, (150, 150, 150))
    
    def draw_heart(self, x, y, size, color):
        points = []
        for i in range(360):
            angle = math.radians(i)
            t = angle
            heart_x = 16 * (math.sin(t) ** 3)
            heart_y = -(13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t))
            scale = size / 35
            points.append((x + int(heart_x * scale) + size // 2, 
                          y + int(heart_y * scale) + size // 2))
        pygame.draw.polygon(self.screen, color, points)
    
    def draw_weapon_icon(self, weapon, x, y):
        if weapon == WEAPON_SINGLE:
            pygame.draw.circle(self.screen, (255, 255, 100), (x + 10, y + 10), 8)
        elif weapon == WEAPON_DOUBLE:
            pygame.draw.circle(self.screen, (100, 255, 100), (x + 5, y + 10), 6)
            pygame.draw.circle(self.screen, (100, 255, 100), (x + 18, y + 10), 6)
        elif weapon == WEAPON_SPREAD:
            font = self.get_font(20)
            text = font.render("※", True, (100, 150, 255))
            self.screen.blit(text, (x, y + 2))
    
    def handle_menu_events(self, events):
        mouse_click = False
        
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_click = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    self.start_game()
        
        return mouse_click
    
    def draw_menu(self, mouse_click):
        self.screen.fill((10, 20, 50))
        
        for i in range(30):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 3)
            brightness = random.randint(50, 150)
            pygame.draw.circle(self.screen, (brightness, brightness, brightness), (x, y), size)
        
        title_rect = self.draw_text("飞机大战", SCREEN_WIDTH // 2, 150, 48, (255, 220, 50), center=True)
        
        start_rect = self.draw_button("开始游戏", SCREEN_WIDTH // 2 - 80, 300, 160, 50, self.mouse_pos)
        exit_rect = self.draw_button("退出", SCREEN_WIDTH // 2 - 80, 380, 160, 50, self.mouse_pos)
        
        self.draw_text("方向键移动 | 空格射击 | Q切换武器 | ESC暂停", 
                      SCREEN_WIDTH // 2, 700, 16, (150, 150, 150), center=True)
        
        if mouse_click:
            if self.check_button_click(start_rect, self.mouse_pos, mouse_click):
                self.start_game()
            elif self.check_button_click(exit_rect, self.mouse_pos, mouse_click):
                self.running = False
    
    def start_game(self):
        self.init_game_vars()
        
        if WEAPON_SINGLE not in self.weapons:
            self.weapons.append(WEAPON_SINGLE)
        if WEAPON_DOUBLE not in self.weapons:
            self.weapons.append(WEAPON_DOUBLE)
        if WEAPON_SPREAD not in self.weapons:
            self.weapons.append(WEAPON_SPREAD)
        
        self.current_weapon_index = 0
        self.state = STATE_PLAYING
        self.spawn_enemies()
    
    def handle_paused_events(self, events):
        mouse_click = False
        
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_click = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.state = STATE_PLAYING
        
        return mouse_click
    
    def draw_paused(self, mouse_click):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        self.draw_text("游戏暂停", SCREEN_WIDTH // 2, 150, 42, (255, 255, 255), center=True)
        
        resume_rect = self.draw_button("继续游戏", SCREEN_WIDTH // 2 - 90, 280, 180, 45, self.mouse_pos)
        menu_rect = self.draw_button("返回主菜单", SCREEN_WIDTH // 2 - 90, 350, 180, 45, self.mouse_pos)
        exit_rect = self.draw_button("退出程序", SCREEN_WIDTH // 2 - 90, 420, 180, 45, self.mouse_pos)
        
        if mouse_click:
            if self.check_button_click(resume_rect, self.mouse_pos, mouse_click):
                self.state = STATE_PLAYING
            elif self.check_button_click(menu_rect, self.mouse_pos, mouse_click):
                self.state = STATE_MENU
            elif self.check_button_click(exit_rect, self.mouse_pos, mouse_click):
                self.running = False
    
    def handle_gameover_events(self, events):
        mouse_click = False
        
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_click = True
        
        return mouse_click
    
    def draw_gameover(self, mouse_click):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        self.draw_text("Game Over", SCREEN_WIDTH // 2, 180, 56, (255, 50, 50), center=True, bold=True)
        
        self.draw_text(f"最终得分: {self.score}", SCREEN_WIDTH // 2, 280, 32, (255, 255, 255), center=True)
        self.draw_text(f"最高等级: {self.level}", SCREEN_WIDTH // 2, 330, 24, (200, 200, 100), center=True)
        
        restart_rect = self.draw_button("重新开始", SCREEN_WIDTH // 2 - 90, 420, 180, 45, self.mouse_pos)
        menu_rect = self.draw_button("返回主菜单", SCREEN_WIDTH // 2 - 90, 490, 180, 45, self.mouse_pos)
        
        if mouse_click:
            if self.check_button_click(restart_rect, self.mouse_pos, mouse_click):
                self.start_game()
            elif self.check_button_click(menu_rect, self.mouse_pos, mouse_click):
                self.state = STATE_MENU
    
    def handle_playing_events(self, events, current_time):
        space_pressed = False
        
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.state = STATE_PAUSED
                if event.key == pygame.K_q or event.key == pygame.K_Q:
                    if len(self.weapons) > 1:
                        old_index = self.current_weapon_index
                        self.current_weapon_index = (self.current_weapon_index + 1) % len(self.weapons)
                        if old_index != self.current_weapon_index:
                            self.sound_manager.play('switch')
                if event.key == pygame.K_SPACE:
                    space_pressed = True
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_SPACE:
                    space_pressed = False
        
        keys = pygame.key.get_pressed()
        move_speed = 6
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.hero.y -= move_speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.hero.y += move_speed
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.hero.x -= move_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.hero.x += move_speed
        
        if keys[pygame.K_SPACE]:
            space_pressed = True
        
        self.hero.x = max(0, min(self.hero.x, SCREEN_WIDTH - self.hero.width))
        self.hero.y = max(0, min(self.hero.y, SCREEN_HEIGHT - self.hero.height))
        
        return space_pressed
    
    def player_shoot(self, current_time):
        weapon = self.weapons[self.current_weapon_index]
        fire_rate = max(0.08, 0.15 - self.weapon_level * 0.02)
        
        if current_time - self.hero.last_shot_time < fire_rate:
            return
        
        self.hero.last_shot_time = current_time
        self.sound_manager.play('shoot')
        
        center_x = self.hero.x + self.hero.width // 2
        top_y = self.hero.y
        
        bullet_speed = 12 + self.weapon_level * 2
        base_damage = 1
        
        if weapon == WEAPON_SINGLE:
            damage = base_damage * (1 + self.weapon_level * 0.3)
            self.player_bullets.append(Bullet(center_x - 4, top_y - 10, 0, -bullet_speed, damage))
        
        elif weapon == WEAPON_DOUBLE:
            damage = base_damage * 0.8 * (1 + self.weapon_level * 0.2)
            self.player_bullets.append(Bullet(center_x - 20, top_y - 5, 0, -bullet_speed, damage))
            self.player_bullets.append(Bullet(center_x + 12, top_y - 5, 0, -bullet_speed, damage))
        
        elif weapon == WEAPON_SPREAD:
            damage = base_damage * 0.5 * (1 + self.weapon_level * 0.2)
            angles = [-30, -15, 0, 15, 30]
            for angle in angles:
                rad = math.radians(angle)
                dx = math.sin(rad) * bullet_speed * 0.5
                dy = -math.cos(rad) * bullet_speed
                self.player_bullets.append(Bullet(center_x - 4, top_y - 5, dx, dy, damage))
    
    def check_collisions(self, current_time):
        for bullet in self.player_bullets[:]:
            for enemy in self.enemies[:]:
                if enemy.dead:
                    continue
                if self.rect_collision(
                    bullet.x, bullet.y, bullet.width, bullet.height,
                    enemy.x, enemy.y, enemy.width, enemy.height
                ):
                    enemy.life -= bullet.damage
                    self.player_bullets.remove(bullet)
                    
                    if enemy.life <= 0:
                        enemy.dead = True
                        self.explosions.append(Explosion(enemy.x + enemy.width // 2, enemy.y + enemy.height // 2))
                        self.score += 100 * self.level
                        self.sound_manager.play('explosion')
                    break
        
        for bullet in self.enemy_bullets[:]:
            if not self.hero.invincible and self.rect_collision(
                bullet.x, bullet.y, bullet.width, bullet.height,
                self.hero.x + 10, self.hero.y + 10, self.hero.width - 20, self.hero.height - 20
            ):
                self.enemy_bullets.remove(bullet)
                self.hero_hit(current_time)
        
        for enemy in self.enemies[:]:
            if not enemy.dead and self.rect_collision(
                enemy.x, enemy.y, enemy.width, enemy.height,
                self.hero.x + 5, self.hero.y + 5, self.hero.width - 10, self.hero.height - 10
            ):
                self.hero.lives = 0
                self.explosions.append(Explosion(self.hero.x + self.hero.width // 2, self.hero.y + self.hero.height // 2))
                self.sound_manager.play('explosion')
                self.state = STATE_GAME_OVER
    
    def hero_hit(self, current_time):
        self.hero.lives -= 1
        self.hero.invincible = True
        self.hero.invincible_start = current_time
        self.sound_manager.play('hit')
        
        if self.hero.lives <= 0:
            self.explosions.append(Explosion(self.hero.x + self.hero.width // 2, self.hero.y + self.hero.height // 2))
            self.sound_manager.play('explosion')
            self.state = STATE_GAME_OVER
    
    def rect_collision(self, x1, y1, w1, h1, x2, y2, w2, h2):
        return (x1 < x2 + w2 and x1 + w1 > x2 and
                y1 < y2 + h2 and y1 + h1 > y2)
    
    def update_playing(self, current_time, space_pressed):
        if self.hero.invincible:
            if current_time - self.hero.invincible_start > self.hero.invincible_duration:
                self.hero.invincible = False
        
        if space_pressed:
            self.player_shoot(current_time)
        
        self.spawn_enemies()
        
        for enemy in self.enemies[:]:
            enemy.update()
            
            if enemy.y > SCREEN_HEIGHT + 50:
                self.enemies.remove(enemy)
                continue
            
            if not enemy.dead and random.random() < 0.008:
                bullet_x = enemy.x + enemy.width // 2 - 4
                bullet_y = enemy.y + enemy.height
                self.enemy_bullets.append(Bullet(bullet_x, bullet_y, 0, 5, 1, (255, 50, 50)))
            
            if enemy.dead and enemy.explosion_complete:
                self.enemies.remove(enemy)
        
        for bullet in self.player_bullets[:]:
            bullet.update()
            if bullet.y < -20 or bullet.y > SCREEN_HEIGHT + 20 or \
               bullet.x < -20 or bullet.x > SCREEN_WIDTH + 20:
                self.player_bullets.remove(bullet)
        
        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if bullet.y > SCREEN_HEIGHT + 20:
                self.enemy_bullets.remove(bullet)
        
        for explosion in self.explosions[:]:
            explosion.update()
            if explosion.complete:
                self.explosions.remove(explosion)
        
        self.check_collisions(current_time)
    
    def draw_playing(self, current_time):
        self.draw_background()
        
        for explosion in self.explosions:
            explosion.draw(self.screen)
        
        for enemy in self.enemies:
            enemy.draw(self.screen)
        
        for bullet in self.player_bullets:
            bullet.draw(self.screen)
        
        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)
        
        if not self.hero.invincible or int(current_time * 10) % 2 == 0:
            self.hero.draw(self.screen)
        
        self.draw_ui()
        self.update_levelup(current_time)
    
    def run(self):
        while self.running:
            current_time = pygame.time.get_ticks() / 1000.0
            events = pygame.event.get()
            
            if self.state == STATE_MENU:
                mouse_click = self.handle_menu_events(events)
                self.draw_menu(mouse_click)
            
            elif self.state == STATE_PLAYING:
                space_pressed = self.handle_playing_events(events, current_time)
                self.update_playing(current_time, space_pressed)
                self.draw_playing(current_time)
            
            elif self.state == STATE_PAUSED:
                mouse_click = self.handle_paused_events(events)
                self.draw_playing(current_time)
                self.draw_paused(mouse_click)
            
            elif self.state == STATE_GAME_OVER:
                mouse_click = self.handle_gameover_events(events)
                self.draw_background()
                self.draw_gameover(mouse_click)
            
            pygame.display.update()
            self.clock.tick(60)
        
        pygame.quit()


class Hero:
    def __init__(self):
        self.width = 60
        self.height = 70
        self.x = SCREEN_WIDTH // 2 - self.width // 2
        self.y = SCREEN_HEIGHT - 120
        
        self.lives = 3
        self.invincible = False
        self.invincible_start = 0
        self.invincible_duration = 1.5
        
        self.last_shot_time = 0
    
    def draw(self, screen):
        x, y = self.x, self.y
        w, h = self.width, self.height
        
        pygame.draw.polygon(screen, (80, 120, 255), [
            (x + w // 2, y),
            (x + w // 4, y + h // 3),
            (x, y + h // 2),
            (x + w // 6, y + h),
            (x + w // 3, y + h * 3 // 4),
            (x + w * 2 // 3, y + h * 3 // 4),
            (x + w * 5 // 6, y + h),
            (x + w, y + h // 2),
            (x + w * 3 // 4, y + h // 3),
        ])
        
        pygame.draw.polygon(screen, (120, 160, 255), [
            (x + w // 2, y + h // 8),
            (x + w // 3, y + h // 4),
            (x + w // 2, y + h // 3),
            (x + w * 2 // 3, y + h // 4),
        ])
        
        flame_intensity = random.randint(150, 255)
        pygame.draw.ellipse(screen, (255, flame_intensity, 50), 
                            (x + w // 4 - 3, y + h - 8, 12, 12))
        pygame.draw.ellipse(screen, (255, flame_intensity, 50), 
                            (x + w * 3 // 4 - 9, y + h - 8, 12, 12))


class Enemy:
    def __init__(self):
        self.width = 50
        self.height = 45
        self.x = random.randint(0, SCREEN_WIDTH - self.width)
        self.y = -self.height - random.randint(0, 100)
        
        self.speed_y = random.uniform(1.5, 3.5)
        self.speed_x = random.choice([-1, 0, 1]) * random.uniform(0.5, 1.5)
        
        self.life = 2 + random.randint(0, 2)
        self.max_life = self.life
        
        self.dead = False
        self.explosion_frame = 0
        self.explosion_complete = False
    
    def update(self):
        if not self.dead:
            self.y += self.speed_y
            self.x += self.speed_x
            
            if self.x <= 0 or self.x >= SCREEN_WIDTH - self.width:
                self.speed_x = -self.speed_x
        else:
            self.explosion_frame += 0.2
            if self.explosion_frame >= 10:
                self.explosion_complete = True
    
    def draw(self, screen):
        if not self.dead:
            x, y = self.x, self.y
            w, h = self.width, self.height
            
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
                              (x + w // 2, y + h // 2), 8)
            
            if self.life < self.max_life:
                bar_width = w
                bar_height = 4
                pygame.draw.rect(screen, (60, 60, 60), 
                                (x, y - 8, bar_width, bar_height))
                life_ratio = self.life / self.max_life
                pygame.draw.rect(screen, (255, 80, 80), 
                                (x, y - 8, int(bar_width * life_ratio), bar_height))
        else:
            frame = int(self.explosion_frame)
            x = self.x + self.width // 2
            y = self.y + self.height // 2
            
            colors = [(255, 100, 50), (255, 200, 50), (255, 255, 100)]
            
            for i in range(min(frame + 1, 6)):
                radius = 8 + i * 6 + int(self.explosion_frame * 2)
                color = colors[i % len(colors)]
                width = max(1, 6 - i)
                pygame.draw.circle(screen, color, (x, y), radius, width)


class Bullet:
    def __init__(self, x, y, dx, dy, damage, color=None):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.damage = damage
        self.width = 8
        self.height = 14
        self.color = color if color else (255, 255, 100)
    
    def update(self):
        self.x += self.dx
        self.y += self.dy
    
    def draw(self, screen):
        pygame.draw.ellipse(screen, self.color, 
                           (self.x, self.y, self.width, self.height))
        pygame.draw.ellipse(screen, tuple(min(255, c + 50) for c in self.color), 
                           (self.x + 1, self.y + 2, self.width - 2, self.height - 4))


class Explosion:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.frame = 0
        self.max_frames = 15
        self.complete = False
    
    def update(self):
        self.frame += 0.5
        if self.frame >= self.max_frames:
            self.complete = True
    
    def draw(self, screen):
        progress = self.frame / self.max_frames
        radius = int(10 + progress * 40)
        alpha = int(255 * (1 - progress))
        
        colors = [
            (255, 50 + int(progress * 100), 50),
            (255, 150 + int(progress * 50), 50),
            (255, 200, 100),
        ]
        
        for i, color in enumerate(colors):
            r = max(1, radius - i * 8)
            if r > 0:
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, color + (max(0, alpha - i * 50),), (r, r), r)
                screen.blit(s, (self.x - r, self.y - r))


if __name__ == "__main__":
    game = Game()
    game.run()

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

DIFFICULTY_EASY = "简单"
DIFFICULTY_NORMAL = "普通"
DIFFICULTY_HARD = "困难"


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
        self.sounds['switch'] = self.create_beep(1200, 0.08, 0.25)
        self.sounds['levelup'] = self.create_beep(1000, 0.2, 0.3)
        self.sounds['explosion'] = self.create_beep(150, 0.25, 0.4)
        self.sounds['hit'] = self.create_beep(200, 0.12, 0.3)
        self.sounds['shoot'] = self.create_beep(600, 0.04, 0.1)
        self.sounds['click'] = self.create_beep(900, 0.05, 0.15)


class FontManager:
    def __init__(self):
        self.fonts = {}
        self.font_paths = [
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simkai.ttf",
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


class DifficultySettings:
    def __init__(self):
        self.settings = {
            DIFFICULTY_EASY: {
                'enemy_speed': 2.0,
                'max_enemies': 3,
                'enemy_shoot': False,
                'enemy_shoot_interval': 9999,
                'player_lives': 5,
                'enemy_hp_multiplier': 1.0,
                'color': (80, 220, 80),
            },
            DIFFICULTY_NORMAL: {
                'enemy_speed': 4.0,
                'max_enemies': 5,
                'enemy_shoot': True,
                'enemy_shoot_interval': 1.5,
                'player_lives': 3,
                'enemy_hp_multiplier': 1.0,
                'color': (255, 220, 50),
            },
            DIFFICULTY_HARD: {
                'enemy_speed': 6.0,
                'max_enemies': 8,
                'enemy_shoot': True,
                'enemy_shoot_interval': 0.8,
                'player_lives': 2,
                'enemy_hp_multiplier': 1.5,
                'color': (255, 80, 80),
            }
        }
    
    def get(self, difficulty, key):
        return self.settings[difficulty][key]


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("飞机大战")
        self.clock = pygame.time.Clock()
        
        self.font_manager = FontManager()
        self.sound_manager = SoundManager()
        self.sound_manager.init_default_sounds()
        self.difficulty_settings = DifficultySettings()
        
        self.state = STATE_MENU
        self.running = True
        
        self.selected_difficulty = DIFFICULTY_NORMAL
        
        self.init_game_vars()
    
    def init_game_vars(self):
        self.hero = None
        self.enemies = []
        self.player_bullets = []
        self.enemy_bullets = []
        self.explosions = []
        
        self.score = 0
        self.level = 1
        self.exp = 0
        self.exp_to_next = 100
        
        self.levelup_message = None
        self.levelup_start_time = 0
        
        self.weapons = [WEAPON_SINGLE, WEAPON_DOUBLE, WEAPON_SPREAD]
        self.current_weapon_index = 0
        
        self.mouse_pos = (0, 0)
        self.mouse_clicked = False
        
        self.space_held = False
    
    def start_game(self, difficulty):
        self.selected_difficulty = difficulty
        self.init_game_vars()
        
        settings = self.difficulty_settings.settings[difficulty]
        
        self.hero = Hero(settings['player_lives'])
        self.state = STATE_PLAYING
        self.spawn_initial_enemies()
        
        self.sound_manager.play('click')
    
    def spawn_initial_enemies(self):
        max_enemies = self.difficulty_settings.get(self.selected_difficulty, 'max_enemies')
        for _ in range(max_enemies):
            enemy = self.create_enemy()
            enemy.y = random.randint(-200, -50)
            self.enemies.append(enemy)
    
    def create_enemy(self):
        settings = self.difficulty_settings.settings[self.selected_difficulty]
        enemy = Enemy()
        enemy.speed_y = settings['enemy_speed'] * random.uniform(0.8, 1.2)
        enemy.max_life = int(enemy.max_life * settings['enemy_hp_multiplier'])
        enemy.life = enemy.max_life
        enemy.shoot_interval = settings['enemy_shoot_interval']
        enemy.can_shoot = settings['enemy_shoot']
        return enemy
    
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
    
    def draw_button(self, text, x, y, width, height, mouse_pos, mouse_clicked,
                   normal_color=(50, 50, 80), hover_color=(80, 80, 120),
                   text_color=(255, 255, 255), border_color=(200, 200, 200),
                   clicked_action=None):
        rect = pygame.Rect(x, y, width, height)
        
        is_hovered = rect.collidepoint(mouse_pos)
        
        if is_hovered:
            pygame.draw.rect(self.screen, hover_color, rect)
            current_text_color = (255, 255, 0)
        else:
            pygame.draw.rect(self.screen, normal_color, rect)
            current_text_color = text_color
        
        pygame.draw.rect(self.screen, border_color, rect, 2)
        
        font = self.get_font(26)
        text_surface = font.render(text, True, current_text_color)
        text_rect = text_surface.get_rect(center=rect.center)
        self.screen.blit(text_surface, text_rect)
        
        if is_hovered and mouse_clicked and clicked_action:
            self.sound_manager.play('click')
            clicked_action()
        
        return rect
    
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
        
        diff_color = self.difficulty_settings.get(self.selected_difficulty, 'color')
        self.draw_text(f"难度: {self.selected_difficulty}", 15, 45, 20, diff_color)
        
        self.draw_text(f"等级: {self.level}", 15, 70, 20, (200, 200, 100))
        
        exp_bar_width = 200
        exp_bar_height = 10
        exp_bar_x = SCREEN_WIDTH // 2 - exp_bar_width // 2
        exp_bar_y = 15
        
        pygame.draw.rect(self.screen, (60, 60, 60), 
                        (exp_bar_x, exp_bar_y, exp_bar_width, exp_bar_height))
        
        exp_ratio = self.exp / self.exp_to_next
        pygame.draw.rect(self.screen, (80, 220, 80), 
                        (exp_bar_x, exp_bar_y, int(exp_bar_width * exp_ratio), exp_bar_height))
        
        pygame.draw.rect(self.screen, (100, 100, 100), 
                        (exp_bar_x, exp_bar_y, exp_bar_width, exp_bar_height), 1)
        
        self.draw_text(f"经验: {self.exp}/{self.exp_to_next}", 
                      SCREEN_WIDTH // 2, 30, 14, (180, 180, 180), center=True)
        
        for i in range(self.hero.lives):
            self.draw_heart(SCREEN_WIDTH - 40 - i * 35, 15, 25, (255, 50, 50))
        
        current_weapon = self.weapons[self.current_weapon_index]
        weapon_box = pygame.Rect(SCREEN_WIDTH - 130, SCREEN_HEIGHT - 70, 120, 60)
        pygame.draw.rect(self.screen, (30, 30, 50), weapon_box)
        pygame.draw.rect(self.screen, (100, 100, 150), weapon_box, 2)
        
        weapon_color = (255, 255, 100)
        if current_weapon == WEAPON_DOUBLE:
            weapon_color = (100, 255, 100)
        elif current_weapon == WEAPON_SPREAD:
            weapon_color = (100, 150, 255)
        
        self.draw_weapon_icon(current_weapon, SCREEN_WIDTH - 115, SCREEN_HEIGHT - 55)
        self.draw_text(current_weapon, SCREEN_WIDTH - 80, SCREEN_HEIGHT - 50, 20, weapon_color)
        
        self.draw_text("按Q切换", SCREEN_WIDTH - 120, SCREEN_HEIGHT - 25, 16, (150, 150, 150))
    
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
        level_bonus = min(3, self.level)
        if weapon == WEAPON_SINGLE:
            size = 8 + level_bonus
            pygame.draw.circle(self.screen, (255, 255, 100), (x + 10, y + 10), size)
            pygame.draw.circle(self.screen, (255, 255, 200), (x + 10, y + 10), size - 2)
        elif weapon == WEAPON_DOUBLE:
            size = 6 + level_bonus
            pygame.draw.circle(self.screen, (100, 255, 100), (x + 5, y + 10), size)
            pygame.draw.circle(self.screen, (100, 255, 100), (x + 18, y + 10), size)
            pygame.draw.circle(self.screen, (150, 255, 150), (x + 5, y + 10), size - 2)
            pygame.draw.circle(self.screen, (150, 255, 150), (x + 18, y + 10), size - 2)
        elif weapon == WEAPON_SPREAD:
            font = self.get_font(22)
            text = font.render("※", True, (100, 150, 255))
            self.screen.blit(text, (x, y))
    
    def draw_levelup_message(self, current_time):
        if self.levelup_message and current_time - self.levelup_start_time < 2.0:
            progress = (current_time - self.levelup_start_time) / 2.0
            alpha = 1.0
            if progress > 0.7:
                alpha = 1.0 - (progress - 0.7) / 0.3
            
            font = self.get_font(52, bold=True)
            text = font.render(self.levelup_message, True, (255, 255, 50))
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
            
            temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            temp_surface.blit(text, text_rect)
            temp_surface.set_alpha(int(255 * alpha))
            self.screen.blit(temp_surface, (0, 0))
    
    def handle_events(self):
        self.mouse_clicked = False
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.mouse_clicked = True
            
            elif event.type == pygame.KEYDOWN:
                if self.state == STATE_MENU:
                    if event.key == pygame.K_RETURN:
                        self.start_game(DIFFICULTY_NORMAL)
                
                elif self.state == STATE_PLAYING:
                    if event.key == pygame.K_ESCAPE:
                        self.state = STATE_PAUSED
                        self.sound_manager.play('click')
                    
                    elif event.key == pygame.K_q:
                        old_index = self.current_weapon_index
                        self.current_weapon_index = (self.current_weapon_index + 1) % len(self.weapons)
                        if old_index != self.current_weapon_index:
                            self.sound_manager.play('switch')
                    
                    elif event.key == pygame.K_SPACE:
                        self.space_held = True
                
                elif self.state == STATE_PAUSED:
                    if event.key == pygame.K_ESCAPE:
                        self.state = STATE_PLAYING
                
                elif self.state == STATE_GAME_OVER:
                    if event.key == pygame.K_RETURN:
                        self.start_game(self.selected_difficulty)
            
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_SPACE:
                    self.space_held = False
    
    def draw_menu(self):
        self.screen.fill((10, 20, 50))
        
        for i in range(50):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 3)
            brightness = random.randint(50, 150)
            pygame.draw.circle(self.screen, (brightness, brightness, brightness), (x, y), size)
        
        self.draw_text("飞机大战", SCREEN_WIDTH // 2, 120, 52, (255, 220, 50), center=True)
        
        self.draw_text("选择难度", SCREEN_WIDTH // 2, 200, 28, (200, 200, 200), center=True)
        
        settings = self.difficulty_settings.settings
        
        def start_easy(): self.start_game(DIFFICULTY_EASY)
        def start_normal(): self.start_game(DIFFICULTY_NORMAL)
        def start_hard(): self.start_game(DIFFICULTY_HARD)
        
        easy_settings = settings[DIFFICULTY_EASY]
        self.draw_button("简单", SCREEN_WIDTH // 2 - 80, 280, 160, 50,
                        self.mouse_pos, self.mouse_clicked,
                        normal_color=(30, 80, 30), hover_color=(50, 120, 50),
                        border_color=easy_settings['color'],
                        clicked_action=start_easy)
        
        normal_settings = settings[DIFFICULTY_NORMAL]
        self.draw_button("普通", SCREEN_WIDTH // 2 - 80, 350, 160, 50,
                        self.mouse_pos, self.mouse_clicked,
                        normal_color=(80, 70, 30), hover_color=(120, 100, 50),
                        border_color=normal_settings['color'],
                        clicked_action=start_normal)
        
        hard_settings = settings[DIFFICULTY_HARD]
        self.draw_button("困难", SCREEN_WIDTH // 2 - 80, 420, 160, 50,
                        self.mouse_pos, self.mouse_clicked,
                        normal_color=(80, 30, 30), hover_color=(120, 50, 50),
                        border_color=hard_settings['color'],
                        clicked_action=start_hard)
        
        y = 500
        self.draw_text("简单: 速度慢, 3架敌机, 不发射子弹, 5条命", 
                      SCREEN_WIDTH // 2, y, 16, (100, 220, 100), center=True)
        self.draw_text("普通: 速度中等, 5架敌机, 发射子弹, 3条命", 
                      SCREEN_WIDTH // 2, y + 25, 16, (255, 220, 50), center=True)
        self.draw_text("困难: 速度快, 8架敌机, 快速发射, 2条命, 敌机血厚", 
                      SCREEN_WIDTH // 2, y + 50, 16, (255, 100, 100), center=True)
        
        self.draw_text("方向键/WASD移动 | 空格射击 | Q切换武器 | ESC暂停", 
                      SCREEN_WIDTH // 2, 720, 15, (150, 150, 150), center=True)
    
    def draw_paused(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        self.draw_text("游戏暂停", SCREEN_WIDTH // 2, 150, 42, (255, 255, 255), center=True)
        
        def resume(): 
            self.state = STATE_PLAYING
        def restart(): 
            self.start_game(self.selected_difficulty)
        def go_menu(): 
            self.state = STATE_MENU
        
        self.draw_button("继续游戏", SCREEN_WIDTH // 2 - 90, 250, 180, 45,
                        self.mouse_pos, self.mouse_clicked,
                        clicked_action=resume)
        
        self.draw_button("重新开始", SCREEN_WIDTH // 2 - 90, 320, 180, 45,
                        self.mouse_pos, self.mouse_clicked,
                        clicked_action=restart)
        
        self.draw_button("返回主菜单", SCREEN_WIDTH // 2 - 90, 390, 180, 45,
                        self.mouse_pos, self.mouse_clicked,
                        clicked_action=go_menu)
    
    def draw_gameover(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        self.draw_text("Game Over", SCREEN_WIDTH // 2, 150, 56, (255, 50, 50), center=True, bold=True)
        
        self.draw_text(f"最终得分: {self.score}", SCREEN_WIDTH // 2, 250, 32, (255, 255, 255), center=True)
        self.draw_text(f"最高等级: {self.level}", SCREEN_WIDTH // 2, 295, 24, (200, 200, 100), center=True)
        
        diff_color = self.difficulty_settings.get(self.selected_difficulty, 'color')
        self.draw_text(f"难度: {self.selected_difficulty}", SCREEN_WIDTH // 2, 330, 20, diff_color, center=True)
        
        def restart(): 
            self.start_game(self.selected_difficulty)
        def go_menu(): 
            self.state = STATE_MENU
        
        self.draw_button("重新开始", SCREEN_WIDTH // 2 - 90, 400, 180, 45,
                        self.mouse_pos, self.mouse_clicked,
                        clicked_action=restart)
        
        self.draw_button("返回主菜单", SCREEN_WIDTH // 2 - 90, 470, 180, 45,
                        self.mouse_pos, self.mouse_clicked,
                        clicked_action=go_menu)
    
    def player_shoot(self, current_time):
        if not self.space_held:
            return
        
        weapon = self.weapons[self.current_weapon_index]
        fire_rate = max(0.08, 0.18 - self.level * 0.02)
        
        if current_time - self.hero.last_shot_time < fire_rate:
            return
        
        self.hero.last_shot_time = current_time
        self.sound_manager.play('shoot')
        
        center_x = self.hero.x + self.hero.width // 2
        top_y = self.hero.y
        
        bullet_speed = 12 + self.level * 2
        base_damage = 1.0 + (self.level - 1) * 0.3
        bullet_size_bonus = min(4, self.level)
        
        if weapon == WEAPON_SINGLE:
            bullet = Bullet(center_x - 4 - bullet_size_bonus // 2, top_y - 10, 
                          0, -bullet_speed, base_damage, 
                          size_bonus=bullet_size_bonus)
            self.player_bullets.append(bullet)
        
        elif weapon == WEAPON_DOUBLE:
            damage = base_damage * 0.8
            self.player_bullets.append(Bullet(center_x - 25, top_y - 5, 
                                             0, -bullet_speed, damage,
                                             size_bonus=bullet_size_bonus))
            self.player_bullets.append(Bullet(center_x + 13, top_y - 5, 
                                             0, -bullet_speed, damage,
                                             size_bonus=bullet_size_bonus))
        
        elif weapon == WEAPON_SPREAD:
            damage = base_damage * 0.5
            angles = [-30, -15, 0, 15, 30]
            for angle in angles:
                rad = math.radians(angle)
                dx = math.sin(rad) * bullet_speed * 0.5
                dy = -math.cos(rad) * bullet_speed
                self.player_bullets.append(Bullet(center_x - 4, top_y - 5, 
                                                 dx, dy, damage,
                                                 size_bonus=bullet_size_bonus))
    
    def add_exp(self, amount):
        self.exp += amount
        while self.exp >= self.exp_to_next:
            self.exp -= self.exp_to_next
            self.level += 1
            self.levelup_message = "LEVEL UP!"
            self.levelup_start_time = pygame.time.get_ticks() / 1000.0
            self.exp_to_next = int(100 * (1 + (self.level - 1) * 0.2))
            self.sound_manager.play('levelup')
    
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
                        self.explosions.append(Explosion(
                            enemy.x + enemy.width // 2, 
                            enemy.y + enemy.height // 2
                        ))
                        self.score += 100 * self.level
                        self.add_exp(5)
                        self.sound_manager.play('explosion')
                    break
        
        for bullet in self.enemy_bullets[:]:
            if not self.hero.invincible and self.rect_collision(
                bullet.x, bullet.y, bullet.width, bullet.height,
                self.hero.x + 10, self.hero.y + 10, 
                self.hero.width - 20, self.hero.height - 20
            ):
                self.enemy_bullets.remove(bullet)
                self.hero_hit(current_time)
        
        for enemy in self.enemies[:]:
            if not enemy.dead and self.rect_collision(
                enemy.x, enemy.y, enemy.width, enemy.height,
                self.hero.x + 5, self.hero.y + 5, 
                self.hero.width - 10, self.hero.height - 10
            ):
                self.hero.lives = 0
                self.explosions.append(Explosion(
                    self.hero.x + self.hero.width // 2, 
                    self.hero.y + self.hero.height // 2
                ))
                self.sound_manager.play('explosion')
                self.state = STATE_GAME_OVER
    
    def hero_hit(self, current_time):
        self.hero.lives -= 1
        self.hero.invincible = True
        self.hero.invincible_start = current_time
        self.sound_manager.play('hit')
        
        if self.hero.lives <= 0:
            self.explosions.append(Explosion(
                self.hero.x + self.hero.width // 2, 
                self.hero.y + self.hero.height // 2
            ))
            self.sound_manager.play('explosion')
            self.state = STATE_GAME_OVER
    
    def rect_collision(self, x1, y1, w1, h1, x2, y2, w2, h2):
        return (x1 < x2 + w2 and x1 + w1 > x2 and
                y1 < y2 + h2 and y1 + h1 > y2)
    
    def update_game(self, current_time):
        if self.hero:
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
            
            self.hero.x = max(0, min(self.hero.x, SCREEN_WIDTH - self.hero.width))
            self.hero.y = max(0, min(self.hero.y, SCREEN_HEIGHT - self.hero.height))
        
        if self.hero.invincible:
            if current_time - self.hero.invincible_start > self.hero.invincible_duration:
                self.hero.invincible = False
        
        self.player_shoot(current_time)
        
        max_enemies = self.difficulty_settings.get(self.selected_difficulty, 'max_enemies')
        while len(self.enemies) < max_enemies:
            enemy = self.create_enemy()
            enemy.y = -enemy.height - random.randint(50, 150)
            enemy.x = random.randint(0, SCREEN_WIDTH - enemy.width)
            self.enemies.append(enemy)
        
        for enemy in self.enemies[:]:
            enemy.update(current_time)
            
            if enemy.y > SCREEN_HEIGHT + 50:
                self.enemies.remove(enemy)
                continue
            
            if enemy.can_shoot and not enemy.dead:
                if current_time - enemy.last_shot_time > enemy.shoot_interval:
                    bullet_x = enemy.x + enemy.width // 2 - 4
                    bullet_y = enemy.y + enemy.height
                    self.enemy_bullets.append(Bullet(bullet_x, bullet_y, 0, 5, 1, (255, 50, 50)))
                    enemy.last_shot_time = current_time
            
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
    
    def draw_game(self, current_time):
        self.draw_background()
        
        for explosion in self.explosions:
            explosion.draw(self.screen)
        
        for enemy in self.enemies:
            enemy.draw(self.screen)
        
        for bullet in self.player_bullets:
            bullet.draw(self.screen)
        
        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)
        
        if not self.hero.invincible or int(current_time * 8) % 2 == 0:
            self.hero.draw(self.screen)
        
        self.draw_ui()
        self.draw_levelup_message(current_time)
    
    def run(self):
        while self.running:
            current_time = pygame.time.get_ticks() / 1000.0
            
            self.handle_events()
            
            if self.state == STATE_MENU:
                self.draw_menu()
            
            elif self.state == STATE_PLAYING:
                self.update_game(current_time)
                self.draw_game(current_time)
            
            elif self.state == STATE_PAUSED:
                self.draw_game(current_time)
                self.draw_paused()
            
            elif self.state == STATE_GAME_OVER:
                self.draw_background()
                self.draw_gameover()
            
            pygame.display.update()
            self.clock.tick(60)
        
        pygame.quit()


class Hero:
    def __init__(self, lives):
        self.width = 60
        self.height = 70
        self.x = SCREEN_WIDTH // 2 - self.width // 2
        self.y = SCREEN_HEIGHT - 120
        
        self.lives = lives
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
        self.y = -self.height
        
        self.speed_y = 3.0
        self.speed_x = random.choice([-1, 0, 1]) * random.uniform(0.3, 0.8)
        
        self.max_life = 3
        self.life = self.max_life
        
        self.dead = False
        self.explosion_frame = 0
        self.explosion_complete = False
        
        self.can_shoot = True
        self.shoot_interval = 1.5
        self.last_shot_time = 0
    
    def update(self, current_time=None):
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
            
            bar_width = w
            bar_height = 4
            pygame.draw.rect(screen, (60, 60, 60), 
                            (x, y - 8, bar_width, bar_height))
            life_ratio = max(0, self.life / self.max_life)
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
    def __init__(self, x, y, dx, dy, damage, color=None, size_bonus=0):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.damage = damage
        self.size_bonus = size_bonus
        self.width = 8 + size_bonus
        self.height = 14 + size_bonus
        self.color = color if color else (255, 255, 100)
    
    def update(self):
        self.x += self.dx
        self.y += self.dy
    
    def draw(self, screen):
        inner_color = tuple(min(255, c + 50) for c in self.color)
        
        pygame.draw.ellipse(screen, self.color, 
                           (self.x, self.y, self.width, self.height))
        pygame.draw.ellipse(screen, inner_color, 
                           (self.x + 1, self.y + 2, 
                            self.width - 2, self.height - 4))
        
        if self.size_bonus > 0:
            brighter = tuple(min(255, c + 30) for c in inner_color)
            pygame.draw.ellipse(screen, brighter,
                               (self.x + 2, self.y + 3,
                                self.width - 4, self.height - 6))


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
        
        colors = [
            (255, 50 + int(progress * 100), 50),
            (255, 150 + int(progress * 50), 50),
            (255, 200, 100),
        ]
        
        for i, color in enumerate(colors):
            r = max(1, radius - i * 8)
            if r > 0:
                alpha = int(255 * (1 - progress) - i * 40)
                if alpha > 0:
                    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                    pygame.draw.circle(s, color + (max(0, alpha),), (r, r), r)
                    screen.blit(s, (self.x - r, self.y - r))


if __name__ == "__main__":
    game = Game()
    game.run()

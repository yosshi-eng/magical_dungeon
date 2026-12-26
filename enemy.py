import pygame
import math
import random
from settings import *
from skills import damage_enemy


class DamageNumber(pygame.sprite.Sprite):
    def __init__(self, x, y, amount):
        super().__init__()
        font = pygame.font.SysFont(None, 26, bold=True)
        self.image = font.render(f"-{int(amount)}", True, (255, 235, 120))
        self.rect = self.image.get_rect(center=(x, y))
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)
        self.timer = 0.7

    def update(self, dt, **kwargs):
        self.timer -= dt
        self.y -= 45 * dt
        self.rect.y = round(self.y)
        self.image.set_alpha(max(0, min(255, int(255 * self.timer / 0.7))))
        if self.timer <= 0:
            self.kill()


class Enemy(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((ENEMY_SIZE, ENEMY_SIZE))
        self.image.fill(ENEMY_COLOR)
        self.rect = self.image.get_rect()
        self.rect.topleft = (x, y)
        self.x = float(x)
        self.y = float(y)
        self.speed = ENEMY_SPEED
        self.hp = 30
        self.max_hp = 30
        self.exp_value = 25
        self.stun_timer = 0
        self.damage_flash_timer = 0
        
    def stun(self, duration):
        self.stun_timer = max(self.stun_timer, duration)
        
    def take_damage(self, amount, all_sprites=None):
        self.hp -= amount
        self.damage_flash_timer = 0.12
        if all_sprites is not None:
            all_sprites.add(DamageNumber(self.rect.centerx, self.rect.top - 10, amount))
        if self.hp <= 0:
            self.kill()

    def update_damage_flash(self, dt):
        if self.damage_flash_timer <= 0:
            return False
        self.damage_flash_timer = max(0, self.damage_flash_timer - dt)
        if self.damage_flash_timer <= 0:
            return False
        self.image.fill((255, 255, 255))
        return True

    def has_line_of_sight(self, target, game_map):
        # プレイヤーと敵のグリッド座標を計算
        x0 = self.rect.centerx // TILE_SIZE
        y0 = self.rect.centery // TILE_SIZE
        x1 = target.rect.centerx // TILE_SIZE
        y1 = target.rect.centery // TILE_SIZE

        # ブレゼンハムの線分描画アルゴリズムを用いた視線判定
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        x, y = x0, y0
        sx = -1 if x0 > x1 else 1
        sy = -1 if y0 > y1 else 1

        if dx > dy:
            err = dx / 2.0
            while x != x1:
                if 0 <= x < game_map.width and 0 <= y < game_map.height:
                    if game_map.tiles[x][y]:  # 壁がある場合は視線が遮られている
                        return False
                err -= dy
                if err < 0:
                    y += sy
                    err += dx
                x += sx
        else:
            err = dy / 2.0
            while y != y1:
                if 0 <= x < game_map.width and 0 <= y < game_map.height:
                    if game_map.tiles[x][y]:
                        return False
                err -= dx
                if err < 0:
                    x += sx
                    err += dy
                y += sy
        return True

    def update(self, dt, **kwargs):
        if self.stun_timer > 0:
            self.stun_timer -= dt
            self.image.fill((200, 200, 200)) # Stunned color (gray)
        else:
            self.image.fill(ENEMY_COLOR)
        self.update_damage_flash(dt)
            
        player = kwargs.get('player', None)
        game_map = kwargs.get('game_map', None)

        if player and game_map and self.stun_timer <= 0:
            if self.rect.colliderect(player.rect):
                player.take_contact_damage(self, 10)

            # 視線（壁に遮られていないか）を確認
            if self.has_line_of_sight(player, game_map):
                dx = player.rect.centerx - self.rect.centerx
                dy = player.rect.centery - self.rect.centery
                dist = math.hypot(dx, dy)
                if dist > 0:
                    dx /= dist
                    dy /= dist
                    
                self.x += dx * self.speed * dt
                self.y += dy * self.speed * dt
                
                self.rect.x = round(self.x)
                self.rect.y = round(self.y)
                
                # Simple collision with walls
                self.collide_with_walls('x', game_map)
                self.collide_with_walls('y', game_map)

    def collide_with_walls(self, dir, game_map):
        for wall in game_map.rects:
            if self.rect.colliderect(wall):
                if dir == 'x':
                    if self.x < wall.left:
                        self.x = wall.left - self.rect.width
                    elif self.x > wall.left:
                        self.x = wall.right
                    self.rect.x = round(self.x)
                if dir == 'y':
                    if self.y < wall.top:
                        self.y = wall.top - self.rect.height
                    elif self.y > wall.top:
                        self.y = wall.bottom
                    self.rect.y = round(self.y)


class HostileProjectile(pygame.sprite.Sprite):
    reflected = False
    hit_invincibility = 0

    def update(self, dt, **kwargs):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.check_collision(**kwargs)

    def check_collision(self, **kwargs):
        self.rect.centerx = round(self.x)
        self.rect.centery = round(self.y)

        game_map = kwargs.get("game_map")
        if game_map:
            if self.x < 0 or self.x > game_map.width * TILE_SIZE or self.y < 0 or self.y > game_map.height * TILE_SIZE:
                self.kill()
                return
            for wall in game_map.rects:
                if self.rect.colliderect(wall):
                    self.kill()
                    return

        player = kwargs.get("player")
        if self.reflected:
            for enemy in kwargs.get("enemies", ()):
                if self.rect.colliderect(enemy.rect):
                    damage_enemy(self.owner, enemy, self.damage, all_sprites=kwargs.get("all_sprites"),
                                 apply_attack_bonus=False)
                    self.kill()
                    break
            return

        if player is None:
            return
        barrier = getattr(player, "barrier_skill", None)
        if barrier and barrier.protecting:
            distance = math.hypot(self.x - player.rect.centerx, self.y - player.rect.centery)
            if distance <= barrier.RADIUS + self.rect.width / 2:
                self.reflected = True
                self.owner = player
                self.vx, self.vy = -self.vx, -self.vy
                self.damage = round(self.damage * 1.5)
                self.image.fill((0, 0, 0, 0))
                pygame.draw.circle(self.image, (110, 255, 240), self.image.get_rect().center,
                                   self.rect.width // 2)
                return
        if self.rect.colliderect(player.rect):
            player.take_damage(self.damage, invincibility_duration=self.hit_invincibility)
            self.kill()


class EnemyProjectile(HostileProjectile):
    damage = 8
    hit_invincibility = 0.7

    def __init__(self, x, y, target_x, target_y):
        super().__init__()
        size = 10
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (220, 80, 255), (size // 2, size // 2), size // 2)
        self.rect = self.image.get_rect(center=(x, y))
        self.x = float(x)
        self.y = float(y)

        dx = target_x - x
        dy = target_y - y
        dist = math.hypot(dx, dy)
        speed = 360
        if dist > 0:
            self.vx = (dx / dist) * speed
            self.vy = (dy / dist) * speed
        else:
            self.vx, self.vy = speed, 0


class BossProjectile(HostileProjectile):
    def __init__(self, x, y, vx, vy, damage=20):
        super().__init__()
        size = 14
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 70, 120), (size // 2, size // 2), size // 2)
        pygame.draw.circle(self.image, (255, 180, 210), (size // 2, size // 2), size // 2, 2)
        self.rect = self.image.get_rect(center=(x, y))
        self.x = float(x)
        self.y = float(y)
        self.vx = vx
        self.vy = vy
        self.damage = damage


class PincerProjectile(BossProjectile):
    TURN_LEFT = "left"
    TURN_RIGHT = "right"

    def __init__(self, x, y, vx, vy, approach_time, bend=0):
        super().__init__(x, y, vx, vy, damage=20)
        self.approach_time = approach_time
        self.elapsed = 0.0
        self.origin = pygame.Vector2(x, y)
        self.forward = pygame.Vector2(vx, vy)
        normal = pygame.Vector2(-vy, vx).normalize()
        self.turn = bend in (self.TURN_LEFT, self.TURN_RIGHT)
        if self.turn:
            self.target = self.origin + self.forward * approach_time
            radius = self.forward.length() * approach_time / math.sqrt(2)
            self.entry = self.forward.normalize() * radius
            self.exit = normal * (radius if bend == self.TURN_RIGHT else -radius)
            self.x, self.y = self.target - self.entry - self.exit
            self.rect.center = round(self.x), round(self.y)
        else:
            self.offset = normal * bend

    def update(self, dt, **kwargs):
        if self.reflected:
            return super().update(dt, **kwargs)
        self.elapsed += dt
        t = min(self.elapsed / self.approach_time, 1.0)
        if self.turn:
            # Follow a quarter circle, then continue along its final tangent.
            angle = t * math.pi / 2
            extra = (self.elapsed / self.approach_time - t) * math.pi / 2
            self.x, self.y = (self.target + self.entry * (math.sin(angle) - 1)
                              + self.exit * (extra - math.cos(angle)))
            velocity = (self.entry * math.cos(angle) + self.exit * math.sin(angle)) * (math.pi / (2 * self.approach_time))
        else:
            arc = math.sin(math.pi * t) ** 2
            self.x, self.y = self.origin + self.forward * self.elapsed + self.offset * arc
            velocity = self.forward + self.offset * (math.pi * math.sin(2 * math.pi * t) / self.approach_time)
        self.vx, self.vy = velocity
        # Allow incoming shots to enter the arena even when aimed near a wall.
        if t < 1:
            kwargs.pop("game_map", None)
        self.check_collision(**kwargs)


class PincerBoss(Enemy):
    ATTACK_INTERVAL_RANGE = (0.5, 1.3)
    SPAWN_DISTANCE = 180
    SHOT_SPEED = 240
    BENDS = (-80, PincerProjectile.TURN_LEFT, 0, PincerProjectile.TURN_RIGHT, 80)

    def __init__(self, x, y):
        super().__init__(x, y)
        size = ENEMY_SIZE * 2
        self.image = pygame.Surface((size, size))
        self.color = (156, 65, 185)
        self.image.fill(self.color)
        self.rect = self.image.get_rect(center=(x, y))
        self.x, self.y = self.rect.topleft
        self.hp = self.max_hp = 500
        self.exp_value = 250
        self.shot_timer = random.uniform(*self.ATTACK_INTERVAL_RANGE)
        self.horizontal = True

    def update(self, dt, **kwargs):
        self.stun_timer = max(0, self.stun_timer - dt)
        self.image.fill((200, 200, 200) if self.stun_timer else self.color)
        self.update_damage_flash(dt)
        player = kwargs.get("player")
        sprites = kwargs.get("all_sprites")
        if player is None or sprites is None or self.stun_timer > 0:
            return

        self.shot_timer -= dt
        if self.shot_timer > 1e-9:
            return
        self.shot_timer += random.uniform(*self.ATTACK_INTERVAL_RANGE)
        x, y = player.rect.center
        bend = random.choice(self.BENDS)
        scaled_hp = self.hp * 3
        count = 2 + (scaled_hp <= 2 * self.max_hp) + (scaled_hp <= self.max_hp)
        start = pygame.Vector2(-1, 0) if self.horizontal else pygame.Vector2(0, -1)
        for index in range(count):
            dx, dy = start.rotate(360 * index / count)
            sprites.add(PincerProjectile(
                x + dx * self.SPAWN_DISTANCE, y + dy * self.SPAWN_DISTANCE,
                -dx * self.SHOT_SPEED, -dy * self.SHOT_SPEED,
                self.SPAWN_DISTANCE / self.SHOT_SPEED, bend,
            ))
        self.horizontal = not self.horizontal


class BossDamageZone(pygame.sprite.Sprite):
    def __init__(self, x, y, warning_duration=1.0, duration=3.0):
        super().__init__()
        self.radius = 56
        self.warning_timer = warning_duration
        self.timer = duration
        self.damage_timer = 0

        size = self.radius * 2
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        self.warning_image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.warning_image, (255, 180, 40, 45), (self.radius, self.radius), self.radius)
        pygame.draw.circle(self.warning_image, (255, 220, 80, 190), (self.radius, self.radius), self.radius, 3)
        self.active_image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.active_image, (255, 40, 60, 80), (self.radius, self.radius), self.radius)
        pygame.draw.circle(self.active_image, (255, 120, 120, 190), (self.radius, self.radius), self.radius, 3)
        self.image = self.warning_image
        self.rect = self.image.get_rect(center=(x, y))

    def update(self, dt, **kwargs):
        if self.warning_timer > 0:
            self.warning_timer -= dt
            if self.warning_timer <= 0:
                self.image = self.active_image
            return

        self.timer -= dt
        self.damage_timer -= dt
        if self.timer <= 0:
            self.kill()
            return

        if self.damage_timer > 0:
            return

        player = kwargs.get("player")
        if player:
            dist = math.hypot(player.rect.centerx - self.rect.centerx, player.rect.centery - self.rect.centery)
            if dist <= self.radius:
                player.take_damage(30)
                self.damage_timer = 0.5


class BossDefeatEffect:
    FLASH_DURATION = 0.9
    EXPLOSION_DURATION = 0.65

    def __init__(self, boss):
        self.rect = boss.rect.copy()
        self.image = boss.image.copy()
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += dt
        return self.elapsed >= self.FLASH_DURATION + self.EXPLOSION_DURATION

    def draw(self, screen, camera):
        rect = camera.apply(self)
        if self.elapsed < self.FLASH_DURATION:
            if int(self.elapsed / 0.1) % 2 == 0:
                screen.blit(self.image, rect)
            else:
                pygame.draw.rect(screen, (255, 220, 255), rect)
            return

        progress = (self.elapsed - self.FLASH_DURATION) / self.EXPLOSION_DURATION
        radius = round(42 + 126 * progress)
        fade = 1 - progress
        shockwave = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        center = (radius + 1, radius + 1)
        pygame.draw.circle(shockwave, (255, 110, 40, round(110 * fade)), center, radius)
        pygame.draw.circle(shockwave, (255, 215, 100, round(255 * fade)), center, radius, 4)
        core_radius = round(52 * fade)
        pygame.draw.circle(shockwave, (255, 245, 210, round(255 * fade)), center, min(radius, core_radius))
        for index in range(18):
            angle = math.tau * index / 18
            distance = radius * (0.55 + 0.13 * (index % 4))
            spark = (
                center[0] + round(math.cos(angle) * distance),
                center[1] + round(math.sin(angle) * distance),
            )
            pygame.draw.circle(shockwave, (255, 185, 65, round(255 * fade)), spark, 2 + index % 3)
        screen.blit(shockwave, shockwave.get_rect(center=rect.center))


class BossClone(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        size = ENEMY_SIZE
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (160, 40, 210), (0, 0, size, size))
        pygame.draw.rect(self.image, (240, 150, 255), (3, 3, size - 6, size - 6), 2)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self, *args, **kwargs):
        pass


class RangedEnemy(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.image.fill((180, 60, 220))
        self.speed = ENEMY_SPEED * 0.75
        self.hp = 25
        self.max_hp = 25
        self.exp_value = 35
        self.shoot_timer = 1.0
        self.shoot_cooldown = 1.8
        self.preferred_range = 360

    def update(self, dt, **kwargs):
        if self.stun_timer > 0:
            self.stun_timer -= dt
            self.image.fill((200, 200, 200))
        else:
            self.image.fill((180, 60, 220))
        self.update_damage_flash(dt)

        self.shoot_timer = max(0, self.shoot_timer - dt)
        player = kwargs.get("player")
        game_map = kwargs.get("game_map")
        all_sprites = kwargs.get("all_sprites")

        if not player or not game_map or self.stun_timer > 0:
            return

        if self.rect.colliderect(player.rect):
            player.take_contact_damage(self, 8)

        can_see_player = self.has_line_of_sight(player, game_map)
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            dx /= dist
            dy /= dist

        if can_see_player and self.shoot_timer <= 0 and all_sprites:
            projectile = EnemyProjectile(
                self.rect.centerx,
                self.rect.centery,
                player.rect.centerx,
                player.rect.centery,
            )
            all_sprites.add(projectile)
            self.shoot_timer = self.shoot_cooldown

        if not can_see_player or dist > self.preferred_range:
            self.x += dx * self.speed * dt
            self.y += dy * self.speed * dt
        elif dist < self.preferred_range * 0.55:
            self.x -= dx * self.speed * dt
            self.y -= dy * self.speed * dt
        else:
            return

        self.rect.x = round(self.x)
        self.rect.y = round(self.y)
        self.collide_with_walls("x", game_map)
        self.collide_with_walls("y", game_map)


class DashEnemy(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.image.fill((255, 140, 40))
        self.speed = ENEMY_SPEED * 0.9
        self.hp = 18
        self.max_hp = 18
        self.exp_value = 30
        self.dash_timer = 0
        self.dash_cooldown_timer = 0.8
        self.dash_duration = 0.25
        self.dash_speed = 520
        self.dash_vx = 0
        self.dash_vy = 0

    def update(self, dt, **kwargs):
        if self.stun_timer > 0:
            self.stun_timer -= dt
            self.image.fill((200, 200, 200))
        elif self.dash_timer > 0:
            self.image.fill((255, 210, 80))
        else:
            self.image.fill((255, 140, 40))
        self.update_damage_flash(dt)

        player = kwargs.get("player")
        game_map = kwargs.get("game_map")
        if not player or not game_map:
            return

        if self.stun_timer > 0:
            return

        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer -= dt

        if self.rect.colliderect(player.rect):
            player.take_contact_damage(self, 12 if self.dash_timer > 0 else 8)

        if self.dash_timer > 0:
            self.dash_timer -= dt
            self.x += self.dash_vx * dt
            self.y += self.dash_vy * dt
            self.rect.x = round(self.x)
            self.collide_with_walls("x", game_map)
            self.rect.y = round(self.y)
            self.collide_with_walls("y", game_map)
            return

        if self.has_line_of_sight(player, game_map):
            dx = player.rect.centerx - self.rect.centerx
            dy = player.rect.centery - self.rect.centery
            dist = math.hypot(dx, dy)
            if dist > 0:
                dx /= dist
                dy /= dist
            else:
                dx, dy = 1, 0

            if self.dash_cooldown_timer <= 0:
                self.dash_timer = self.dash_duration
                self.dash_cooldown_timer = 1.4
                self.dash_vx = dx * self.dash_speed
                self.dash_vy = dy * self.dash_speed
                return

            self.x += dx * self.speed * dt
            self.y += dy * self.speed * dt
            self.rect.x = round(self.x)
            self.collide_with_walls("x", game_map)
            self.rect.y = round(self.y)
            self.collide_with_walls("y", game_map)


class CloneShooter(Enemy):
    def __init__(self, x, y, shot_count=1):
        super().__init__(x, y)
        size = ENEMY_SIZE * 2
        self.image = pygame.Surface((size, size))
        self.image.fill((45, 125, 160))
        self.rect = self.image.get_rect(center=(x, y))
        self.x, self.y = self.rect.topleft
        self.hp = self.max_hp = 20
        self.shot_count = shot_count
        self.shot_timer = random.uniform(1.5, 2.0)

    def update(self, dt, **kwargs):
        self.stun_timer = max(0, self.stun_timer - dt)
        self.image.fill((200, 200, 200) if self.stun_timer else (45, 125, 160))
        self.update_damage_flash(dt)
        player = kwargs.get("player")
        all_sprites = kwargs.get("all_sprites")
        if player is None or all_sprites is None or self.stun_timer > 0:
            return

        self.shot_timer -= dt
        if self.shot_timer > 0:
            return

        self.shot_timer = random.uniform(1.5, 2.0)
        x, y = self.rect.center
        aim = math.atan2(player.rect.centery - y, player.rect.centerx - x)
        for index in range(self.shot_count):
            angle = aim + math.radians(12 * (index - (self.shot_count - 1) / 2))
            all_sprites.add(BossProjectile(x, y, 260 * math.cos(angle), 260 * math.sin(angle)))


class BossEnemy(Enemy):
    MAX_HP = 300

    def __init__(self, x, y):
        super().__init__(x, y)
        size = ENEMY_SIZE * 3
        self.image = pygame.Surface((size, size))
        self.image.fill((120, 20, 160))
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)
        self.speed = ENEMY_SPEED * 0.65
        self.hp = self.MAX_HP
        self.max_hp = self.MAX_HP
        self.exp_value = 250
        self.radial_shot_angle = 0
        self.attack_interval_timer = self.get_attack_interval()
        self.current_attack = None
        self.attack1_shots_left = 0
        self.attack1_next_shot_timer = 0
        self.attack2_timer = 0
        self.ultimate_used = False
        self.ultimate_active = False
        self.ultimate_shots_left = 0
        self.ultimate_next_shot_timer = 0
        self.ultimate_clones = []

    def take_damage(self, amount, all_sprites=None):
        if self.ultimate_active:
            return
        super().take_damage(amount, all_sprites=all_sprites)

    def get_attack_interval(self):
        return random.uniform(2.5, 3.5)

    def fire_radial_shot(self, all_sprites):
        bullet_count = 16
        gap_width = 3
        speed = 260
        gap_start = random.randint(0, bullet_count - 1)
        self.radial_shot_angle = (self.radial_shot_angle + math.radians(11)) % (math.pi * 2)

        for index in range(bullet_count):
            gap_offset = (index - gap_start) % bullet_count
            if gap_offset < gap_width:
                continue

            angle = self.radial_shot_angle + (math.pi * 2 * index / bullet_count)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            projectile = BossProjectile(self.rect.centerx, self.rect.centery, vx, vy)
            all_sprites.add(projectile)

    def fire_full_radial_shot(self, all_sprites, origin):
        bullet_count = 8
        speed = 70
        angle_offset = random.random() * math.pi * 2

        for index in range(bullet_count):
            angle = angle_offset + (math.pi * 2 * index / bullet_count)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            projectile = BossProjectile(origin[0], origin[1], vx, vy, damage=40)
            all_sprites.add(projectile)

    def place_damage_zones(self, game_map, all_sprites, player):
        candidates = []
        for tile_x in range(1, game_map.width - 1):
            for tile_y in range(1, game_map.height - 1):
                if not game_map.tiles[tile_x][tile_y]:
                    zone_x = tile_x * TILE_SIZE + TILE_SIZE // 2
                    zone_y = tile_y * TILE_SIZE + TILE_SIZE // 2
                    if math.hypot(zone_x - player.rect.centerx, zone_y - player.rect.centery) <= 500:
                        candidates.append((tile_x, tile_y))

        if not candidates:
            for tile_x in range(1, game_map.width - 1):
                for tile_y in range(1, game_map.height - 1):
                    if not game_map.tiles[tile_x][tile_y]:
                        candidates.append((tile_x, tile_y))

        for tile_x, tile_y in random.sample(candidates, min(4, len(candidates))):
            zone_x = tile_x * TILE_SIZE + TILE_SIZE // 2
            zone_y = tile_y * TILE_SIZE + TILE_SIZE // 2
            all_sprites.add(BossDamageZone(zone_x, zone_y, warning_duration=1.0, duration=3.0))

    def start_attack1(self):
        self.current_attack = "radial"
        self.attack1_shots_left = 3
        self.attack1_next_shot_timer = 0

    def start_attack2(self, game_map, all_sprites, player):
        self.current_attack = "zones"
        self.attack2_timer = 4.0
        self.place_damage_zones(game_map, all_sprites, player)

    def start_random_attack(self, game_map, all_sprites, player):
        if random.choice([True, False]):
            self.start_attack1()
        else:
            self.start_attack2(game_map, all_sprites, player)

    def start_ultimate_attack(self, game_map, all_sprites):
        self.ultimate_used = True
        self.ultimate_active = True
        self.current_attack = "ultimate"
        self.ultimate_shots_left = 3
        self.ultimate_next_shot_timer = 1.0
        self.ultimate_clones = []

        center_x = (game_map.width // 2) * TILE_SIZE + TILE_SIZE // 2
        center_y = (game_map.height // 2) * TILE_SIZE + TILE_SIZE // 2
        self.rect.center = (center_x, center_y)
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)

        clone_tiles = [
            (2, 2),
            (game_map.width - 3, 2),
            (2, game_map.height - 3),
            (game_map.width - 3, game_map.height - 3),
        ]
        for tile_x, tile_y in clone_tiles:
            clone_x = tile_x * TILE_SIZE + TILE_SIZE // 2
            clone_y = tile_y * TILE_SIZE + TILE_SIZE // 2
            clone = BossClone(clone_x, clone_y)
            self.ultimate_clones.append(clone)
            all_sprites.add(clone)

    def update_ultimate_attack(self, dt, all_sprites):
        self.ultimate_next_shot_timer -= dt
        if self.ultimate_shots_left > 0 and self.ultimate_next_shot_timer <= 0:
            self.fire_full_radial_shot(all_sprites, self.rect.center)
            for clone in self.ultimate_clones:
                if clone.alive():
                    self.fire_full_radial_shot(all_sprites, clone.rect.center)
            self.ultimate_shots_left -= 1
            self.ultimate_next_shot_timer = 1.5

        if self.ultimate_shots_left <= 0:
            for clone in self.ultimate_clones:
                clone.kill()
            self.ultimate_clones.clear()
            self.ultimate_active = False
            self.current_attack = None
            self.attack_interval_timer = 5.0

    def update_attacks(self, dt, game_map, all_sprites, player):
        if all_sprites is None:
            return

        if self.ultimate_active:
            self.update_ultimate_attack(dt, all_sprites)
            return

        if self.current_attack is None:
            self.attack_interval_timer -= dt
            if self.attack_interval_timer <= 0:
                self.start_random_attack(game_map, all_sprites, player)
            return

        if self.current_attack == "radial":
            self.attack1_next_shot_timer -= dt
            if self.attack1_shots_left > 0 and self.attack1_next_shot_timer <= 0:
                self.fire_radial_shot(all_sprites)
                self.attack1_shots_left -= 1
                self.attack1_next_shot_timer = 1.0

            if self.attack1_shots_left <= 0:
                self.current_attack = None
                self.attack_interval_timer = self.get_attack_interval()
            return

        if self.current_attack == "zones":
            self.attack2_timer -= dt
            if self.attack2_timer <= 0:
                self.current_attack = None
                self.attack_interval_timer = self.get_attack_interval()

    def update(self, dt, **kwargs):
        if self.stun_timer > 0:
            self.stun_timer -= dt
            self.image.fill((200, 200, 200))
        elif self.ultimate_active and self.ultimate_next_shot_timer > 0 and self.ultimate_shots_left == 3:
            if int(self.ultimate_next_shot_timer * 12) % 2 == 0:
                self.image.fill((255, 255, 180))
            else:
                self.image.fill((180, 80, 240))
        else:
            self.image.fill((120, 20, 160))
        self.update_damage_flash(dt)

        player = kwargs.get("player")
        game_map = kwargs.get("game_map")
        all_sprites = kwargs.get("all_sprites")
        if not player or not game_map or self.stun_timer > 0:
            return

        if not self.ultimate_used and self.hp < self.max_hp * 0.3 and all_sprites:
            self.start_ultimate_attack(game_map, all_sprites)

        self.update_attacks(dt, game_map, all_sprites, player)

        if self.rect.colliderect(player.rect):
            player.take_contact_damage(self, 10)

        if self.ultimate_active:
            return

        if self.has_line_of_sight(player, game_map):
            dx = player.rect.centerx - self.rect.centerx
            dy = player.rect.centery - self.rect.centery
            dist = math.hypot(dx, dy)
            if dist > 0:
                dx /= dist
                dy /= dist

            self.x += dx * self.speed * dt
            self.y += dy * self.speed * dt
            self.rect.x = round(self.x)
            self.collide_with_walls("x", game_map)
            self.rect.y = round(self.y)
            self.collide_with_walls("y", game_map)


class CloneBoss(CloneShooter):
    MAX_HP = 500
    PHASE_INVINCIBILITY_DURATION = 1.0

    def __init__(self, x, y, room):
        super().__init__(x, y)
        self.hp = self.max_hp = self.MAX_HP
        self.exp_value = 250
        center_x, center_y = room.center
        self.clone_columns = (range(center_x + 1, room.x2), range(room.x1, center_x))
        self.clone_rows = (range(room.y1, center_y), range(center_y + 1, room.y2))
        self.clones = pygame.sprite.Group()
        self.phase_invincibility_timer = 0.0

    def get_phase_shot_count(self):
        scaled_hp = self.hp * 3
        return 1 + (scaled_hp < self.max_hp * 2) + (scaled_hp < self.max_hp)

    def take_damage(self, amount, all_sprites=None):
        if self.phase_invincibility_timer > 0:
            return
        super().take_damage(amount, all_sprites=all_sprites)
        if self.hp > 0 and self.get_phase_shot_count() > self.shot_count:
            self.phase_invincibility_timer = self.PHASE_INVINCIBILITY_DURATION

    def spawn_clones(self, enemies, all_sprites):
        for clone in self.clones:
            clone.kill()
        for columns in self.clone_columns:
            for rows in self.clone_rows:
                x = random.choice(columns) * TILE_SIZE + TILE_SIZE // 2
                y = random.choice(rows) * TILE_SIZE + TILE_SIZE // 2
                clone = CloneShooter(x, y, self.shot_count)
                self.clones.add(clone)
                enemies.add(clone)
                all_sprites.add(clone)

    def update(self, dt, **kwargs):
        shot_count = self.get_phase_shot_count()
        if shot_count > self.shot_count:
            self.shot_count = shot_count
            self.spawn_clones(kwargs["enemies"], kwargs["all_sprites"])
        else:
            self.phase_invincibility_timer = max(0.0, self.phase_invincibility_timer - dt)
        super().update(dt, **kwargs)

import pygame
import math
from functools import lru_cache
from pathlib import Path
from settings import *

class Skill:
    def __init__(self, name, mp_cost, cooldown):
        self.name = name
        self.mp_cost = mp_cost
        self.cooldown = cooldown
        self.timer = 0
        
    def use(self, user, target=None, **kwargs):
        """Attempts to use the skill."""
        if self.timer <= 0 and user.mp >= self.mp_cost:
            user.mp -= self.mp_cost
            self.timer = self.cooldown
            self.execute(user, target, **kwargs)
            return True
        return False
        
    def execute(self, user, target, **kwargs):
        """Override this method to implement skill logic."""
        pass
        
    def update(self, dt):
        """Updates the cooldown timer."""
        if self.timer > 0:
            self.timer -= dt

def damage_enemy(
    user,
    enemy,
    amount,
    mp_reward=0,
    all_sprites=None,
    apply_attack_bonus=True,
):
    if apply_attack_bonus:
        amount = round(amount * getattr(user, 'attack_multiplier', 1.0))

    was_alive = getattr(enemy, 'hp', 0) > 0
    enemy.take_damage(amount, all_sprites=all_sprites)
    if was_alive and getattr(enemy, 'hp', 0) <= 0:
        if hasattr(user, 'gain_exp'):
            user.gain_exp(getattr(enemy, 'exp_value', 0))
        if mp_reward > 0:
            user.mp = min(user.max_mp, user.mp + mp_reward)

class SlashEffect(pygame.sprite.Sprite):
    def __init__(self, x, y, angle_deg):
        super().__init__()
        size = 48
        self.image_orig = pygame.Surface((size, size), pygame.SRCALPHA)
        # Draw a simple slash crescent
        pygame.draw.polygon(self.image_orig, (200, 200, 255, 200), [(0, 0), (size, size//2), (0, size)])
        
        self.image = pygame.transform.rotate(self.image_orig, angle_deg)
        self.rect = self.image.get_rect(center=(x, y))
        self.timer = 0.15 # seconds

    def update(self, dt, **kwargs):
        self.timer -= dt
        if self.timer <= 0:
            self.kill()

class NormalAttackSkill(Skill):
    def __init__(self):
        super().__init__("Normal Attack", mp_cost=0, cooldown=0.4)
        
    def execute(self, user, target, **kwargs):
        # target should be world coordinate (x, y)
        dx = target[0] - user.rect.centerx
        dy = target[1] - user.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            dx /= dist
            dy /= dist
        else:
            dx, dy = 1, 0
            
        attack_x = user.rect.centerx + dx * 32
        attack_y = user.rect.centery + dy * 32
        angle = math.degrees(math.atan2(-dy, dx))
        
        all_sprites = kwargs.get('all_sprites')
        if all_sprites:
            effect = SlashEffect(attack_x, attack_y, angle)
            all_sprites.add(effect)
            
        enemies = kwargs.get('enemies')
        # Check collision with enemies using hit_rect
        hit_rect = pygame.Rect(0, 0, 48, 48)
        hit_rect.center = (attack_x, attack_y)
        
        if enemies:
            for e in enemies:
                if e.rect.colliderect(hit_rect):
                    if hasattr(e, 'take_damage'):
                        damage_enemy(user, e, 15, mp_reward=15, all_sprites=all_sprites)


class AxeAttackSkill(Skill):
    def __init__(self):
        super().__init__("Axe Attack", mp_cost=0, cooldown=1.2)
        self.damage = 20

    def execute(self, user, target, **kwargs):
        dx = target[0] - user.rect.centerx
        dy = target[1] - user.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            dx /= dist
            dy /= dist
        else:
            dx, dy = 1, 0

        # Keep the 64px width, but extend the forward reach from about 68px
        # to 102px (roughly 1.5 times the previous range).
        forward_reach = 102
        attack_width = 64
        effect_center_distance = forward_reach / 2
        attack_x = user.rect.centerx + dx * effect_center_distance
        attack_y = user.rect.centery + dy * effect_center_distance
        angle = math.degrees(math.atan2(-dy, dx))

        all_sprites = kwargs.get('all_sprites')
        if all_sprites:
            effect = SlashEffect(attack_x, attack_y, 0)
            effect.image = pygame.transform.scale(
                effect.image_orig,
                (forward_reach, attack_width),
            )
            effect.image = pygame.transform.rotate(effect.image, angle)
            effect.rect = effect.image.get_rect(center=(attack_x, attack_y))
            all_sprites.add(effect)

        enemies = kwargs.get('enemies')
        if enemies:
            for enemy in enemies:
                enemy_dx = enemy.rect.centerx - user.rect.centerx
                enemy_dy = enemy.rect.centery - user.rect.centery
                forward_distance = enemy_dx * dx + enemy_dy * dy
                side_distance = abs(enemy_dx * -dy + enemy_dy * dx)
                enemy_half_size = max(enemy.rect.width, enemy.rect.height) / 2

                in_forward_range = (
                    -enemy_half_size
                    <= forward_distance
                    <= forward_reach + enemy_half_size
                )
                in_side_range = side_distance <= attack_width / 2 + enemy_half_size

                if in_forward_range and in_side_range and hasattr(enemy, 'take_damage'):
                    damage_enemy(
                        user,
                        enemy,
                        self.damage,
                        mp_reward=15,
                        all_sprites=all_sprites,
                    )


class KnifeAttackSkill(Skill):
    def __init__(self):
        super().__init__("Knife Attack", mp_cost=0, cooldown=0.15)

    def execute(self, user, target, **kwargs):
        dx = target[0] - user.rect.centerx
        dy = target[1] - user.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            dx /= dist
            dy /= dist
        else:
            dx, dy = 1, 0

        forward_reach = 32
        attack_width = 64
        attack_x = user.rect.centerx + dx * (forward_reach / 2)
        attack_y = user.rect.centery + dy * (forward_reach / 2)
        angle = math.degrees(math.atan2(-dy, dx))

        all_sprites = kwargs.get('all_sprites')
        if all_sprites:
            effect = SlashEffect(attack_x, attack_y, 0)
            effect.image = pygame.transform.scale(
                effect.image_orig,
                (forward_reach, attack_width),
            )
            effect.image = pygame.transform.rotate(effect.image, angle)
            effect.rect = effect.image.get_rect(center=(attack_x, attack_y))
            all_sprites.add(effect)

        enemies = kwargs.get('enemies')
        if enemies:
            for enemy in enemies:
                enemy_dx = enemy.rect.centerx - user.rect.centerx
                enemy_dy = enemy.rect.centery - user.rect.centery
                forward_distance = enemy_dx * dx + enemy_dy * dy
                side_distance = abs(enemy_dx * -dy + enemy_dy * dx)
                enemy_half_size = max(enemy.rect.width, enemy.rect.height) / 2

                in_forward_range = (
                    -enemy_half_size
                    <= forward_distance
                    <= forward_reach + enemy_half_size
                )
                in_side_range = side_distance <= attack_width / 2 + enemy_half_size

                if in_forward_range and in_side_range and hasattr(enemy, 'take_damage'):
                    damage_enemy(
                        user,
                        enemy,
                        10,
                        mp_reward=15,
                        all_sprites=all_sprites,
                    )


import random


class ThrownKnife(pygame.sprite.Sprite):
    def __init__(self, x, y, owner, target, damage=5):
        super().__init__()
        self.base_image = pygame.Surface((22, 8), pygame.SRCALPHA)
        pygame.draw.polygon(
            self.base_image,
            (225, 235, 245),
            [(0, 1), (16, 1), (22, 4), (16, 7), (0, 7)],
        )
        pygame.draw.rect(self.base_image, (110, 75, 45), (0, 1, 6, 6))
        self.image = self.base_image
        self.rect = self.image.get_rect(center=(x, y))
        self.x = float(x)
        self.y = float(y)
        self.owner = owner
        self.target = target
        self.damage = damage
        self.speed = 700
        self.lifetime = 2.0
        self.hit_enemies = set()

        dx = target.rect.centerx - x
        dy = target.rect.centery - y
        distance = math.hypot(dx, dy)
        if distance > 0:
            dx /= distance
            dy /= distance
        else:
            dx, dy = 1, 0
        self.vx = dx * self.speed
        self.vy = dy * self.speed
        angle = math.degrees(math.atan2(-dy, dx))
        self.image = pygame.transform.rotate(self.base_image, angle)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self, dt, **kwargs):
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.kill()
            return

        old_center = (round(self.x), round(self.y))
        self.x += self.vx * dt
        self.y += self.vy * dt
        center = (round(self.x), round(self.y))
        self.rect = self.image.get_rect(center=center)

        enemies = kwargs.get('enemies')
        if enemies:
            for enemy in list(enemies):
                if enemy in self.hit_enemies or not enemy.alive():
                    continue
                hit_rect = enemy.rect.inflate(self.rect.width, self.rect.height)
                if hit_rect.clipline(old_center, center):
                    damage_enemy(
                        self.owner,
                        enemy,
                        self.damage,
                        all_sprites=kwargs.get('all_sprites'),
                    )
                    self.hit_enemies.add(enemy)

        game_map = kwargs.get('game_map')
        if game_map and (
            self.x < 0
            or self.x > game_map.width * TILE_SIZE
            or self.y < 0
            or self.y > game_map.height * TILE_SIZE
        ):
            self.kill()


class KnifeVolleySkill(Skill):
    def __init__(self):
        super().__init__("Knife Volley", mp_cost=50, cooldown=5.0)
        self.knife_count = 10
        self.damage = 5

    def get_visible_enemies(self, enemies, camera):
        if not enemies or camera is None:
            return []
        screen_rect = pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
        return [
            enemy
            for enemy in enemies
            if enemy.alive() and screen_rect.colliderect(camera.apply(enemy))
        ]

    def use(self, user, target=None, **kwargs):
        visible_enemies = self.get_visible_enemies(
            kwargs.get('enemies'),
            kwargs.get('camera'),
        )
        all_sprites = kwargs.get('all_sprites')
        if (
            not visible_enemies
            or all_sprites is None
            or self.timer > 0
            or user.mp < self.mp_cost
        ):
            return False

        user.mp -= self.mp_cost
        self.timer = self.cooldown
        selected_enemies = random.sample(
            visible_enemies,
            min(self.knife_count, len(visible_enemies)),
        )
        for selected_enemy in selected_enemies:
            all_sprites.add(
                ThrownKnife(
                    user.rect.centerx,
                    user.rect.centery,
                    user,
                    selected_enemy,
                    self.damage,
                )
            )
        return True

class ChargeSkill(Skill):
    def __init__(self):
        super().__init__("Charge", mp_cost=15, cooldown=3.0)
        
    def execute(self, user, target, **kwargs):
        # マウス（target）の方向を計算
        if target:
            dx = target[0] - user.rect.centerx
            dy = target[1] - user.rect.centery
            dist = math.hypot(dx, dy)
            if dist > 0:
                dx /= dist
                dy /= dist
            else:
                dx, dy = 1, 0
        else:
            dx, dy = 1, 0
        
        if hasattr(user, 'start_charge'):
            # 0.3秒間、通常の4倍のスピードで移動し無敵にする
            user.start_charge(dx, dy, duration=0.3, speed_factor=4.0)

class CleaveEffect(pygame.sprite.Sprite):
    DURATION = 0.3
    DISPLAY_SIZE = 280
    PIXEL_SIZE = 2

    def __init__(self, x, y):
        super().__init__()
        self.image = self._steel_ring()
        self.rect = self.image.get_rect(center=(x, y))
        self.timer = self.DURATION

    @classmethod
    @lru_cache(maxsize=1)
    def _steel_ring(cls):
        asset_path = Path(__file__).resolve().parent / "art" / "effects"
        source = pygame.image.load(str(asset_path / "sword-cleave-wind-ring-300x300-v2.png"))
        pixel_grid_size = cls.DISPLAY_SIZE // cls.PIXEL_SIZE
        pixelated_ring = pygame.transform.scale(source, (pixel_grid_size, pixel_grid_size))
        # Sharp reflection bands across the original streaks, preserving alpha.
        steel = ((49, 55, 68), (83, 93, 110), (131, 144, 162),
                 (192, 201, 214), (234, 239, 245), (255, 255, 250))
        for y in range(pixel_grid_size):
            for x in range(pixel_grid_size):
                r, g, b, a = pixelated_ring.get_at((x, y))
                if a:
                    brightness = (2 * r + g + b) // 4
                    band = sum(brightness >= t for t in (104, 123, 141, 162, 202))
                    pixelated_ring.set_at((x, y), (*steel[band], a))
        return pygame.transform.scale(pixelated_ring, (cls.DISPLAY_SIZE, cls.DISPLAY_SIZE))

    def update(self, dt, **kwargs):
        self.timer -= dt
        if self.timer <= 0:
            self.kill()

class CleaveSkill(Skill):
    def __init__(self):
        super().__init__("Cleave", mp_cost=40, cooldown=2.0)
        
    def execute(self, user, target, **kwargs):
        attack_x = user.rect.centerx
        attack_y = user.rect.centery
        hit_radius = 150
        
        all_sprites = kwargs.get('all_sprites')
        if all_sprites:
            effect = CleaveEffect(attack_x, attack_y)
            all_sprites.add(effect)
            
        enemies = kwargs.get('enemies')
        if enemies:
            for e in enemies:
                dist = math.hypot(e.rect.centerx - attack_x, e.rect.centery - attack_y)
                if dist <= hit_radius:
                    if hasattr(e, 'take_damage'):
                        damage_enemy(user, e, 30, all_sprites=all_sprites)


class AxeRicochetProjectile(pygame.sprite.Sprite):
    def __init__(self, user, target, skill):
        super().__init__()
        self.owner = user
        self.skill = skill
        self.image = pygame.Surface(user.rect.size, pygame.SRCALPHA)
        center = (self.image.get_width() // 2, self.image.get_height() // 2)
        radius = min(center) - 1
        pygame.draw.circle(self.image, (255, 170, 45), center, radius)
        pygame.draw.circle(self.image, (255, 240, 160), center, radius, 3)
        self.rect = self.image.get_rect(center=user.rect.center)
        self.x, self.y = map(float, self.rect.center)
        direction = pygame.Vector2(target) - user.rect.center
        if direction.length_squared() == 0:
            direction = pygame.Vector2(1 if user.facing == "right" else -1, 0)
        velocity = direction.normalize() * 500
        self.vx, self.vy = velocity
        self.remaining = skill.duration
        self.damage = round(user.weapon_skills["axe"].damage * user.attack_multiplier)
        self.touching_enemies = set()

    def kill(self):
        super().kill()
        if self.skill.projectile is self:
            self.skill.projectile = None
            self.skill.timer = self.skill.cooldown

    def move_axis(self, axis, distance, walls, viewport):
        if distance == 0:
            return
        if axis == "x":
            self.x += distance
            self.rect.centerx = round(self.x)
        else:
            self.y += distance
            self.rect.centery = round(self.y)
        hits = [wall for wall in walls if self.rect.colliderect(wall)]
        if hits:
            if axis == "x":
                if distance > 0:
                    self.rect.right = min(wall.left for wall in hits)
                else:
                    self.rect.left = max(wall.right for wall in hits)
                self.x = float(self.rect.centerx)
                self.vx = -self.vx
            else:
                if distance > 0:
                    self.rect.bottom = min(wall.top for wall in hits)
                else:
                    self.rect.top = max(wall.bottom for wall in hits)
                self.y = float(self.rect.centery)
                self.vy = -self.vy
        if axis == "x":
            if self.rect.left < viewport.left:
                self.rect.left = viewport.left
                self.vx = abs(self.vx)
                self.x = float(self.rect.centerx)
            elif self.rect.right > viewport.right:
                self.rect.right = viewport.right
                self.vx = -abs(self.vx)
                self.x = float(self.rect.centerx)
        else:
            if self.rect.top < viewport.top:
                self.rect.top = viewport.top
                self.vy = abs(self.vy)
                self.y = float(self.rect.centery)
            elif self.rect.bottom > viewport.bottom:
                self.rect.bottom = viewport.bottom
                self.vy = -abs(self.vy)
                self.y = float(self.rect.centery)

    def update(self, dt, **kwargs):
        if self.owner.hp <= 0:
            self.kill()
            return
        active_dt = min(dt, self.remaining)
        game_map = kwargs.get("game_map")
        camera = kwargs.get("camera")
        offset = camera.camera.topleft if camera is not None else (0, 0)
        viewport = pygame.Rect(-offset[0], -offset[1], SCREEN_WIDTH, SCREEN_HEIGHT)
        walls = game_map.rects if game_map is not None else []
        # Short steps prevent passing through walls or enemies at high speed.
        steps = max(1, math.ceil(max(abs(self.vx), abs(self.vy)) * active_dt / 8))
        step_dt = active_dt / steps
        for _ in range(steps):
            self.move_axis("x", self.vx * step_dt, walls, viewport)
            self.move_axis("y", self.vy * step_dt, walls, viewport)
            touching = {
                enemy for enemy in kwargs.get("enemies", ())
                if enemy.alive() and self.rect.colliderect(enemy.rect)
            }
            for enemy in touching - self.touching_enemies:
                damage_enemy(
                    self.owner, enemy, self.damage,
                    all_sprites=kwargs.get("all_sprites"),
                    apply_attack_bonus=False,
                )
            self.touching_enemies = touching
        self.remaining = max(0.0, self.remaining - dt)
        if self.remaining <= 0:
            self.kill()


class AxeRicochetSkill(Skill):
    def __init__(self):
        super().__init__("Axe Ricochet", mp_cost=40, cooldown=5.0)
        self.duration = 5.0
        self.projectile = None

    @property
    def active(self):
        return self.projectile is not None

    def use(self, user, target=None, **kwargs):
        if (self.active or self.timer > 0 or user.mp < self.mp_cost
                or target is None or kwargs.get("all_sprites") is None):
            return False
        user.mp -= self.mp_cost
        self.projectile = AxeRicochetProjectile(user, target, self)
        kwargs["all_sprites"].add(self.projectile)
        return True

    def update(self, dt):
        if not self.active:
            self.timer = max(0.0, self.timer - dt)

    def cancel_pending(self):
        if self.projectile is not None:
            self.projectile.kill()

class RangedEffect(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        size = 240  # 半径120の円
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        # 紫色の魔法陣のようなエフェクト（爆発エフェクト）
        pygame.draw.circle(self.image, (180, 50, 220, 180), (size//2, size//2), size//2)
        self.rect = self.image.get_rect(center=(x, y))
        self.timer = 0.2

    def update(self, dt, **kwargs):
        self.timer -= dt
        if self.timer <= 0:
            self.kill()

class RangedProjectile(pygame.sprite.Sprite):
    def __init__(self, x, y, target_x, target_y):
        super().__init__()
        size = 12
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 200, 50), (size//2, size//2), size//2)
        self.rect = self.image.get_rect(center=(x, y))
        
        self.x = float(x)
        self.y = float(y)
        
        # 進行方向を計算
        dx = target_x - x
        dy = target_y - y
        dist = math.hypot(dx, dy)
        speed = 500  # 弾速
        if dist > 0:
            self.vx = (dx / dist) * speed
            self.vy = (dy / dist) * speed
        else:
            self.vx, self.vy = speed, 0

    def update(self, dt, **kwargs):
        old_center = (round(self.x), round(self.y))
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.centerx = round(self.x)
        self.rect.centery = round(self.y)
        
        hit = False
        collision_point = None
        collision_distance = float("inf")

        def check_collision(rect):
            nonlocal hit, collision_point, collision_distance
            expanded_rect = rect.inflate(self.rect.width, self.rect.height)
            clipped_line = expanded_rect.clipline(old_center, self.rect.center)
            if not clipped_line:
                return
            point = clipped_line[0]
            distance = math.hypot(point[0] - old_center[0], point[1] - old_center[1])
            if distance < collision_distance:
                hit = True
                collision_point = point
                collision_distance = distance
        
        # 壁との衝突判定
        game_map = kwargs.get('game_map')
        if game_map:
            for wall in game_map.rects:
                check_collision(wall)
                    
        # 敵との衝突判定
        enemies = kwargs.get('enemies')
        if enemies:
            for e in enemies:
                check_collision(e.rect)
                    
        # マップ外判定
        if game_map and (self.x < 0 or self.x > game_map.width * TILE_SIZE or self.y < 0 or self.y > game_map.height * TILE_SIZE):
            self.kill()
            return
            
        if hit:
            if collision_point is not None:
                self.x, self.y = collision_point
                self.rect.center = collision_point
            owner = getattr(self, 'owner', kwargs.get('player'))
            all_sprites = kwargs.get('all_sprites')
            if all_sprites:
                effect = RangedEffect(self.rect.centerx, self.rect.centery)
                all_sprites.add(effect)
                
            if enemies:
                for e in enemies:
                    dist = math.hypot(e.rect.centerx - self.rect.centerx, e.rect.centery - self.rect.centery)
                    if dist <= 120: # 爆発範囲 (半径120)
                        if hasattr(e, 'take_damage'):
                            damage_enemy(owner, e, 70, all_sprites=all_sprites)
            self.kill()

class BarrierSkill(Skill):
    DURATION = 5.0
    RADIUS = 36

    def __init__(self):
        super().__init__("Barrier", mp_cost=50, cooldown=10.0)

    @property
    def protecting(self):
        return self.timer > self.cooldown - self.DURATION


class RangedSkill(Skill):
    def __init__(self):
        super().__init__("Ranged Attack", mp_cost=80, cooldown=10.0)
        
    def execute(self, user, target, **kwargs):
        if not target:
            return
            
        all_sprites = kwargs.get('all_sprites')
        if all_sprites:
            proj = RangedProjectile(user.rect.centerx, user.rect.centery, target[0], target[1])
            proj.owner = user
            all_sprites.add(proj)

class DamageZone(pygame.sprite.Sprite):
    def __init__(self, x, y, owner, duration=10.0, follow_owner=False):
        super().__init__()
        self.owner = owner
        self.timer = duration
        self.damage_timer = 0
        self.radius = 96
        self.follow_owner = follow_owner

        size = self.radius * 2
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 120, 40, 90), (self.radius, self.radius), self.radius)
        pygame.draw.circle(self.image, (255, 210, 80, 170), (self.radius, self.radius), self.radius, 3)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self, dt, **kwargs):
        self.timer -= dt
        self.damage_timer -= dt
        if self.timer <= 0:
            self.kill()
            return

        if self.follow_owner and self.owner:
            self.rect.center = self.owner.rect.center

        if self.damage_timer > 0:
            return

        enemies = kwargs.get('enemies')
        if enemies:
            for enemy in enemies:
                dist = math.hypot(enemy.rect.centerx - self.rect.centerx, enemy.rect.centery - self.rect.centery)
                if dist <= self.radius:
                    damage_enemy(
                        self.owner,
                        enemy,
                        10,
                        all_sprites=kwargs.get('all_sprites'),
                    )

        self.damage_timer = 0.5

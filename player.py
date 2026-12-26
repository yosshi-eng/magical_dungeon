import pygame
from pathlib import Path
from settings import *
from skills import (
    NormalAttackSkill,
    AxeAttackSkill,
    KnifeAttackSkill,
    KnifeVolleySkill,
    ChargeSkill,
    CleaveSkill,
    CleaveEffect,
    AxeRicochetSkill,
    RangedSkill,
    BarrierSkill,
    damage_enemy,
)

class Player(pygame.sprite.Sprite):
    WALK_FRAME_DURATION = 0.3
    ATTACK_POSE_DURATION = 0.15
    CLEAVE_POSE_DIRECTIONS = ("back", "left", "front", "right", "back")
    LEVEL_EXP_THRESHOLDS = {
        2: 100,
        3: 200,
        4: 500,
        5: 1000,
        6: 1500,
        7: 2000,
        8: 2500,
        9: 3000,
        10: 3500,
        11: 4000,
        12: 4500,
        13: 5000,
        14: 5500,
        15: 6000,
        16: 6500,
        17: 7000,
        18: 8000,
        19: 9000,
        20: 10000,
    }
    MAX_LEVEL = 20
    HP_MULTIPLIERS = {2: 1.2, 4: 1.4, 9: 1.6, 13: 1.8, 18: 2.0}
    MP_MULTIPLIERS = {6: 1.2, 11: 1.4, 14: 1.6, 16: 1.8, 19: 2.0}
    ATTACK_MULTIPLIERS = {3: 1.3, 10: 1.5, 15: 2.0, 20: 3.0}
    SPEED_MULTIPLIERS = {7: 1.3, 12: 1.6, 17: 2.0}

    @staticmethod
    def load_vertical_walk_images(sprite_dir, direction, reference_image):
        frames = [
            pygame.image.load(str(sprite_dir / f"protagonist-walk-{direction}-{frame:02d}-v3-source.png"))
            for frame in (1, 2)
        ]
        # Use one crop and scale for both poses to preserve their registration.
        bounds = frames[0].get_bounding_rect(min_alpha=16)
        bounds = bounds.union(frames[1].get_bounding_rect(min_alpha=16))
        reference_bounds = reference_image.get_bounding_rect(min_alpha=16)
        scale = reference_bounds.height / bounds.height
        size = (round(bounds.width * scale), reference_bounds.height)
        images = []
        for frame in frames:
            image = pygame.Surface(reference_image.get_size(), pygame.SRCALPHA)
            resized = pygame.transform.scale(frame.subsurface(bounds), size)
            image.blit(resized, resized.get_rect(
                midbottom=(image.get_width() // 2, reference_bounds.bottom),
            ))
            images.append(image)
        return images

    def __init__(self, x, y):
        super().__init__()
        sprite_dir = Path(__file__).resolve().parent / "art" / "sprites"
        self.idle_images = {
            direction: pygame.image.load(str(sprite_dir / f"protagonist-idle-{direction}-64x64-v3.png"))
            for direction in ("right", "left")
        }
        self.facing = "right"
        self.standing_images = {
            direction: pygame.transform.scale(
                pygame.image.load(str(sprite_dir / f"protagonist-standing-{direction}-v3-source.png")),
                self.idle_images[direction].get_size(),
            )
            for direction in ("right", "left")
        }
        self.walk_images = {
            direction: pygame.transform.scale(
                pygame.image.load(str(sprite_dir / f"protagonist-walk-{direction}-alternate-v3-source.png")),
                self.idle_images[direction].get_size(),
            )
            for direction in ("right", "left")
        }
        self.walk_timer = 0.0
        self.walking_front = False
        self.walking_back = False
        self.front_walk_images = self.load_vertical_walk_images(
            sprite_dir, "front", self.walk_images["right"],
        )
        self.back_walk_images = self.load_vertical_walk_images(
            sprite_dir, "back", self.walk_images["right"],
        )
        self.attack_pose_timer = 0.0
        self.normal_attack_pose = False
        self.cleave_pose = False
        self.sword_swing_images = {
            direction: pygame.transform.scale(
                pygame.image.load(str(sprite_dir / f"protagonist-sword-swing-{direction}-v3-source.png")),
                self.idle_images[direction].get_size(),
            )
            for direction in ("right", "left")
        }
        for direction in ("front", "back"):
            self.sword_swing_images[direction] = pygame.image.load(
                str(sprite_dir / f"protagonist-sword-swing-{direction}-64x64-v3-alt.png"),
            )
        self.attack_facing = self.facing
        self.dash_images = {
            direction: pygame.transform.scale(
                pygame.image.load(str(sprite_dir / f"protagonist-dash-{direction}-v3-source.png")),
                self.idle_images[direction].get_size(),
            )
            for direction in ("right", "left")
        }
        self.bright_dash_images = {}
        for direction, dash_image in self.dash_images.items():
            bright_image = dash_image.copy()
            # Add RGB only, preserving the transparent background.
            bright_image.fill((65, 65, 65), special_flags=pygame.BLEND_RGB_ADD)
            self.bright_dash_images[direction] = bright_image
        self.image = self.idle_images[self.facing].copy()
        # Keep collision size independent of the 64x64 artwork.
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        
        # Position using floats for smooth movement
        self.x = float(x)
        self.y = float(y)
        
        # Stats & Progression
        self.level = 1
        self.exp = 0
        self.exp_to_next = self.LEVEL_EXP_THRESHOLDS[2]
        self.hp = 100
        self.max_hp = 100
        self.mp = 100
        self.max_mp = 100
        self.attack_multiplier = 1.0
        self.speed_multiplier = 1.0
        self.equipped_weapon = "sword"
        self.inventory = []
        self.max_inventory = 5
        self.pending_item = None
        self.item_pickup_message = ""
        self.item_pickup_message_timer = 0
        self.notification_queue = []
        self.pending_rare_reward = False
        self.q_skill = None
        self.has_key = False
        
        # The initial left-click weapon is the sword.
        self.weapon_skills = {
            "sword": NormalAttackSkill(),
            "axe": AxeAttackSkill(),
            "knife": KnifeAttackSkill(),
        }
        # Skills start locked. Weapon-specific level progression can add the
        # IDs "charge", "special", and "ranged" to these sets later.
        self.unlocked_weapon_skills = {
            "sword": set(),
            "axe": set(),
            "knife": set(),
        }
        self.charge_skill = ChargeSkill()
        self.cleave_skill = CleaveSkill()
        self.axe_ricochet_skill = AxeRicochetSkill()
        self.knife_volley_skill = KnifeVolleySkill()
        self.ranged_skill = RangedSkill()
        self.barrier_skill = BarrierSkill()
        self.invincible_timer = 0
        self.damage_flash_timer = 0
        self.contact_damage_cooldowns = {}
        
        self.charge_timer = 0
        self.charge_vx = 0
        self.charge_vy = 0
        self.charge_hit_list = set()
        
        self.aiming_ranged = False
        self.aiming_axe = False
        self.prev_keys = None

    def can_use_weapon_skill(self, skill_id):
        if skill_id == "ranged":
            return self.q_skill is self.ranged_skill
        return skill_id in self.unlocked_weapon_skills.get(
            self.equipped_weapon,
            set(),
        )

    def refresh_weapon_skill_unlocks(self):
        for unlocked_skills in self.unlocked_weapon_skills.values():
            unlocked_skills.clear()
            if self.level >= 5:
                unlocked_skills.add("charge")
            if self.level >= 8:
                unlocked_skills.add("special")

    def gain_exp(self, amount):
        self.exp = min(
            self.exp + amount,
            self.LEVEL_EXP_THRESHOLDS[self.MAX_LEVEL],
        )
        while self.level < self.MAX_LEVEL and self.exp >= self.exp_to_next:
            self.level_up()

    def show_notification(self, message):
        if self.item_pickup_message_timer > 0:
            self.notification_queue.append(message)
            return
        self.item_pickup_message = message
        self.item_pickup_message_timer = 1.5

    def advance_notification(self, dt):
        if self.item_pickup_message_timer > 0:
            self.item_pickup_message_timer = max(
                0,
                self.item_pickup_message_timer - dt,
            )
        if self.item_pickup_message_timer <= 0 and self.notification_queue:
            self.item_pickup_message = self.notification_queue.pop(0)
            self.item_pickup_message_timer = 1.5

    def level_up(self):
        if self.level >= self.MAX_LEVEL:
            return

        self.level += 1
        self.exp_to_next = self.LEVEL_EXP_THRESHOLDS.get(
            self.level + 1,
            self.LEVEL_EXP_THRESHOLDS[self.MAX_LEVEL],
        )
        notification = "LEVEL UP"
        if self.level in self.HP_MULTIPLIERS:
            self.max_hp = round(100 * self.HP_MULTIPLIERS[self.level])
            notification = "HP UP"
        if self.level in self.MP_MULTIPLIERS:
            self.max_mp = round(100 * self.MP_MULTIPLIERS[self.level])
            notification = "MP UP"
        if self.level in self.ATTACK_MULTIPLIERS:
            self.attack_multiplier = self.ATTACK_MULTIPLIERS[self.level]
            notification = "ATTACK UP"
        if self.level in self.SPEED_MULTIPLIERS:
            self.speed_multiplier = self.SPEED_MULTIPLIERS[self.level]
            notification = "SPEED UP"
        if self.level == 5:
            notification = "RMB SKILL UNLOCKED"
        elif self.level == 8:
            notification = "E SKILL UNLOCKED"
        self.hp = self.max_hp
        self.mp = self.max_mp
        self.refresh_weapon_skill_unlocks()
        self.show_notification(f"LV {self.level}  {notification}")

    def start_charge(self, dx, dy, duration, speed_factor):
        if dx > 0:
            self.facing = "right"
        elif dx < 0:
            self.facing = "left"
        self.charge_timer = duration
        current_speed = PLAYER_SPEED * self.speed_multiplier
        self.charge_vx = dx * current_speed * speed_factor
        self.charge_vy = dy * current_speed * speed_factor
        # 無敵時間を突進時間以上に設定して保証する
        self.invincible_timer = max(self.invincible_timer, duration)
        self.charge_hit_list.clear()

    def take_damage(
        self,
        amount,
        flash_duration=0.25,
        invincibility_duration=0,
        ignore_invincibility=False,
    ):
        if self.invincible_timer > 0 and not ignore_invincibility:
            return False

        self.hp -= amount
        self.damage_flash_timer = max(self.damage_flash_timer, flash_duration)
        if invincibility_duration > 0:
            self.invincible_timer = max(self.invincible_timer, invincibility_duration)
        return True

    def take_contact_damage(self, source, amount, cooldown=1.0):
        if self.barrier_skill.protecting:
            return False
        if self.contact_damage_cooldowns.get(source, 0) > 0:
            return False

        if not self.take_damage(amount):
            return False

        self.contact_damage_cooldowns[source] = cooldown
        return True

    def use_attack(self, skill, target, normal_attack=False, **kwargs):
        if not skill.use(self, target=target, **kwargs):
            return False
        if skill is self.cleave_skill:
            self.cleave_pose = True
            self.attack_pose_timer = CleaveEffect.DURATION
            self.walk_timer = 0.0
            return True
        if self.cleave_pose and self.attack_pose_timer > 0:
            return True
        self.cleave_pose = False
        self.attack_facing = self.facing
        if target is not None:
            dx = target[0] - self.rect.centerx
            dy = target[1] - self.rect.centery
            if dx > 0:
                self.facing = "right"
            elif dx < 0:
                self.facing = "left"
            self.attack_facing = self.facing
            if normal_attack and abs(dy) > abs(dx):
                self.attack_facing = "front" if dy > 0 else "back"
        self.attack_pose_timer = self.ATTACK_POSE_DURATION
        self.normal_attack_pose = normal_attack
        self.walk_timer = 0.0
        return True

    def update_appearance(self, moving=False, dt=0.0, moving_front=False, moving_back=False):
        walking_front = moving and moving_front
        walking_back = moving and moving_back and not walking_front
        if walking_front != self.walking_front or walking_back != self.walking_back:
            self.walk_timer = 0.0
        self.walking_front = walking_front
        self.walking_back = walking_back
        if not moving or self.attack_pose_timer > 0 or self.charge_timer > 0:
            self.walk_timer = 0.0
        else:
            self.walk_timer = (self.walk_timer + dt) % (2 * self.WALK_FRAME_DURATION)

        if self.cleave_pose and self.attack_pose_timer > 0:
            directions = self.CLEAVE_POSE_DIRECTIONS
            frame_duration = CleaveEffect.DURATION / len(directions)
            elapsed = CleaveEffect.DURATION - self.attack_pose_timer
            frame_index = min(int(elapsed / frame_duration), len(directions) - 1)
            self.image = self.sword_swing_images[directions[frame_index]].copy()
        elif self.charge_timer > 0:
            # Dash direction takes priority over other attack poses.
            if self.charge_vx > 0:
                self.facing = "right"
            elif self.charge_vx < 0:
                self.facing = "left"
            self.image = self.bright_dash_images[self.facing].copy()
        elif self.attack_pose_timer > 0:
            if self.normal_attack_pose:
                self.image = self.sword_swing_images[self.attack_facing].copy()
            else:
                self.image = self.idle_images[self.facing].copy()
        elif walking_front:
            frame_index = int(self.walk_timer >= self.WALK_FRAME_DURATION)
            self.image = self.front_walk_images[frame_index].copy()
        elif walking_back:
            frame_index = int(self.walk_timer >= self.WALK_FRAME_DURATION)
            self.image = self.back_walk_images[frame_index].copy()
        else:
            alternate_frame = moving and self.walk_timer >= self.WALK_FRAME_DURATION
            if moving:
                frames = self.walk_images if alternate_frame else self.standing_images
            else:
                frames = self.idle_images
            self.image = frames[self.facing].copy()
        if self.charge_timer <= 0 and self.damage_flash_timer > 0 and int(self.damage_flash_timer * 20) % 2 == 0:
            self.image.set_alpha(64)

    def update(self, dt, **kwargs):
        self.attack_pose_timer = max(0.0, self.attack_pose_timer - dt)
        if self.invincible_timer > 0:
            self.invincible_timer -= dt
        if self.damage_flash_timer > 0:
            self.damage_flash_timer -= dt

        for source in list(self.contact_damage_cooldowns):
            next_timer = self.contact_damage_cooldowns[source] - dt
            if next_timer <= 0 or not getattr(source, "alive", lambda: True)():
                del self.contact_damage_cooldowns[source]
            else:
                self.contact_damage_cooldowns[source] = next_timer

        for weapon_skill in self.weapon_skills.values():
            weapon_skill.update(dt)
        self.charge_skill.update(dt)
        self.cleave_skill.update(dt)
        self.axe_ricochet_skill.update(dt)
        self.knife_volley_skill.update(dt)
        if self.q_skill:
            self.q_skill.update(dt)
        
        # MPを少しずつ回復する
        if self.mp < self.max_mp:
            self.mp += 1.5 * dt
            if self.mp > self.max_mp:
                self.mp = self.max_mp

        if kwargs.get('item_window_open', False):
            self.update_appearance()
            return

        if kwargs.get("boss_defeat", False):
            self.update_movement(dt, 0, 0, **kwargs)
            return
        
        keys = pygame.key.get_pressed()
        if self.prev_keys is None:
            self.prev_keys = keys
            
        dx = 0
        dy = 0
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1

        mouse_world_pos = kwargs.get('mouse_world_pos')

        buttons = pygame.mouse.get_pressed()
        if buttons[0]: # left click
            if mouse_world_pos:
                weapon_skill = self.weapon_skills.get(
                    self.equipped_weapon,
                    self.weapon_skills["sword"],
                )
                self.use_attack(weapon_skill, mouse_world_pos, normal_attack=True, **kwargs)

        if buttons[2] and self.can_use_weapon_skill("charge"):
            if mouse_world_pos:
                if self.use_attack(self.charge_skill, mouse_world_pos, **kwargs):
                    self.aiming_ranged = False # 突進したらエイムをキャンセル
                    self.aiming_axe = False

        if self.equipped_weapon == "axe" and self.can_use_weapon_skill("special"):
            skill = self.axe_ricochet_skill
            can_aim = not skill.active and skill.timer <= 0 and self.mp >= skill.mp_cost
            if not can_aim:
                self.aiming_axe = False
            elif keys[pygame.K_e]:
                self.aiming_axe = True
            elif self.prev_keys[pygame.K_e] and self.aiming_axe:
                self.aiming_axe = False
                if mouse_world_pos is not None:
                    self.use_attack(skill, mouse_world_pos, **kwargs)
        else:
            self.aiming_axe = False

        if (keys[pygame.K_e] and self.can_use_weapon_skill("special")
                and self.equipped_weapon != "axe"):
            if self.equipped_weapon == "knife":
                self.use_attack(
                    self.knife_volley_skill,
                    mouse_world_pos,
                    **kwargs,
                )
            else:
                self.use_attack(self.cleave_skill, mouse_world_pos, **kwargs)

        if self.q_skill is self.barrier_skill and keys[pygame.K_q] and not self.prev_keys[pygame.K_q]:
            self.barrier_skill.use(self)

        # Q key hold to aim, release to shoot
        if (
            self.can_use_weapon_skill("ranged")
            and keys[pygame.K_q]
            and not self.prev_keys[pygame.K_q]
        ):
            if self.mp >= self.ranged_skill.mp_cost and self.ranged_skill.timer <= 0:
                self.aiming_ranged = True

        if (
            self.can_use_weapon_skill("ranged")
            and not keys[pygame.K_q]
            and self.prev_keys[pygame.K_q]
        ):
            if getattr(self, 'aiming_ranged', False):
                self.aiming_ranged = False
                if mouse_world_pos:
                    self.use_attack(self.ranged_skill, mouse_world_pos, **kwargs)

        if not self.can_use_weapon_skill("ranged"):
            self.aiming_ranged = False
                    
        self.prev_keys = keys

        self.update_movement(dt, dx, dy, **kwargs)

    def update_movement(self, dt, dx, dy, **kwargs):
        previous_position = (self.x, self.y)
        game_map = kwargs.get('game_map')
        # Normalize diagonal movement so moving diagonally isn't faster
        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071
            
        if self.charge_timer > 0:
            self.charge_timer -= dt
            vx = self.charge_vx * dt
            vy = self.charge_vy * dt
            
            enemies = kwargs.get('enemies')
            if enemies:
                for e in enemies:
                    if self.rect.colliderect(e.rect) and e not in self.charge_hit_list:
                        if hasattr(e, 'take_damage'):
                            damage_enemy(
                                self,
                                e,
                                10,
                                apply_attack_bonus=False,
                                all_sprites=kwargs.get('all_sprites'),
                            ) # 突進によるダメージ
                        if hasattr(e, 'stun'):
                            e.stun(1.5) # 1.5秒間ひるむ
                        self.charge_hit_list.add(e)
        else:
            current_speed = PLAYER_SPEED * self.speed_multiplier
            vx = dx * current_speed * dt
            vy = dy * current_speed * dt
        
        # Move X
        self.x += vx
        self.rect.x = round(self.x)
        if game_map:
            self.collide_with_walls('x', game_map)
            
        # Move Y
        self.y += vy
        self.rect.y = round(self.y)
        if game_map:
            self.collide_with_walls('y', game_map)

        if self.attack_pose_timer <= 0:
            if self.x > previous_position[0]:
                self.facing = "right"
            elif self.x < previous_position[0]:
                self.facing = "left"
        self.update_appearance(
            moving=(self.x, self.y) != previous_position,
            dt=dt,
            moving_front=self.y > previous_position[1],
            moving_back=self.y < previous_position[1],
        )

    def collide_with_walls(self, dir, game_map):
        for wall in game_map.rects:
            if self.rect.colliderect(wall):
                if dir == 'x':
                    if self.x < wall.left: # moving right
                        self.x = wall.left - self.rect.width
                    elif self.x > wall.left: # moving left
                        self.x = wall.right
                    self.rect.x = round(self.x)
                if dir == 'y':
                    if self.y < wall.top: # moving down
                        self.y = wall.top - self.rect.height
                    elif self.y > wall.top: # moving up
                        self.y = wall.bottom
                    self.rect.y = round(self.y)

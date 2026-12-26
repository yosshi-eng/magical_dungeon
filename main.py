import pygame
import sys
import random
import math

from settings import *
from player import Player
from procgen import generate_dungeon, RectRoom
from game_map import GameMap
from camera import Camera
from enemy import (
    Enemy, RangedEnemy, DashEnemy, BossEnemy, BossProjectile, BossDamageZone,
    BossClone, BossDefeatEffect, CloneBoss, CloneShooter, PincerBoss,
)
from chest import Chest, RareChest
from stairs import Stairs
from key_item import Key
from skills import DamageZone

BOSS_FLOOR = 10
BOSS_FLOOR_INTERVAL = 10
SECOND_BOSS_FLOOR = 20
THIRD_BOSS_FLOOR = 30
BOSS_FLOORS = (BOSS_FLOOR, SECOND_BOSS_FLOOR, THIRD_BOSS_FLOOR)
BOSS_ROOM_SIZE = 15
BOSS_MAP_SIZE = BOSS_ROOM_SIZE + 2
BOSS_CENTER_TILE = BOSS_ROOM_SIZE // 2 + 1
GAME_OVER_RETURN_DELAY = 2.0
STARTING_WEAPONS = ("sword", "axe", "knife")


def get_enemy_density_multiplier(floor):
    steps = max(0, (floor - 1) // 5)
    return min(3.0, 1.0 + steps * 0.2)


def spawn_entities(dungeon, rooms, blocked_tiles=None, floor=1):
    blocked_tiles = blocked_tiles or set()
    enemies = pygame.sprite.Group()
    density_multiplier = get_enemy_density_multiplier(floor)

    for room in rooms[1:]:
        if getattr(room, "room_type", "arena") != "arena":
            continue
        room_area = (room.x2 - room.x1) * (room.y2 - room.y1)
        if room_area >= 40:
            num_enemies = random.randint(6, 8)
        else:
            num_enemies = random.randint(3, 4)

        if room.density_factor >= 2.0:
            num_enemies *= 2

        num_enemies = max(1, round(num_enemies * density_multiplier))

        for _ in range(num_enemies):
            for _ in range(20):
                tx = random.randint(room.x1, room.x2 - 1)
                ty = random.randint(room.y1, room.y2 - 1)
                if (tx, ty) in blocked_tiles or dungeon.tiles[tx][ty]:
                    continue
                enemy_roll = random.random()
                if enemy_roll < 0.10:
                    enemy_class = DashEnemy
                elif floor >= 7 and enemy_roll < 0.20:
                    enemy_class = RangedEnemy
                else:
                    enemy_class = Enemy
                enemies.add(enemy_class(tx * TILE_SIZE, ty * TILE_SIZE))
                break

    return enemies


def spawn_chests(dungeon, rooms):
    chests = pygame.sprite.Group()
    occupied_tiles = set()

    for tile_x, tile_y in getattr(dungeon, "dead_ends", []):
        if dungeon.tiles[tile_x][tile_y]:
            continue
        chests.add(Chest(tile_x, tile_y))
        occupied_tiles.add((tile_x, tile_y))

    for room in rooms[1:]:
        if room.density_factor < 2.0:
            continue
        tile_x, tile_y = room.center
        if dungeon.tiles[tile_x][tile_y] or (tile_x, tile_y) in occupied_tiles:
            continue
        chests.add(Chest(tile_x, tile_y))
        occupied_tiles.add((tile_x, tile_y))

    return chests, occupied_tiles


def spawn_stairs(dungeon, rooms, blocked_tiles=None):
    blocked_tiles = blocked_tiles or set()
    stairs = pygame.sprite.Group()
    exit_room = getattr(dungeon, "exit_room", None)

    if exit_room:
        tile_x, tile_y = exit_room.center
        if not dungeon.tiles[tile_x][tile_y] and (tile_x, tile_y) not in blocked_tiles:
            stairs.add(Stairs(tile_x, tile_y))
            return stairs

    candidates = []
    for room in rooms[1:]:
        if getattr(room, "room_type", "arena") != "arena":
            continue
        for tile_x in range(room.x1, room.x2):
            for tile_y in range(room.y1, room.y2):
                if dungeon.tiles[tile_x][tile_y] or (tile_x, tile_y) in blocked_tiles:
                    continue
                candidates.append((tile_x, tile_y))

    if not candidates:
        for tile_x in range(1, dungeon.width - 1):
            for tile_y in range(1, dungeon.height - 1):
                if dungeon.tiles[tile_x][tile_y] or (tile_x, tile_y) in blocked_tiles:
                    continue
                candidates.append((tile_x, tile_y))

    if candidates:
        tile_x, tile_y = random.choice(candidates)
        stairs.add(Stairs(tile_x, tile_y))
    return stairs


def spawn_key(dungeon, rooms, blocked_tiles=None):
    blocked_tiles = blocked_tiles or set()
    candidates = []

    for room in rooms[1:]:
        if getattr(room, "room_type", "arena") != "arena":
            continue
        for tile_x in range(room.x1, room.x2):
            for tile_y in range(room.y1, room.y2):
                if dungeon.tiles[tile_x][tile_y] or (tile_x, tile_y) in blocked_tiles:
                    continue
                candidates.append((tile_x, tile_y))

    if not candidates:
        for tile_x in range(1, dungeon.width - 1):
            for tile_y in range(1, dungeon.height - 1):
                if dungeon.tiles[tile_x][tile_y] or (tile_x, tile_y) in blocked_tiles:
                    continue
                candidates.append((tile_x, tile_y))

    keys = pygame.sprite.Group()
    if candidates:
        tile_x, tile_y = random.choice(candidates)
        keys.add(Key(tile_x, tile_y))
    return keys


def place_player_at_boss_start(player, boss_room):
    start_x = boss_room.center[0] * TILE_SIZE + (TILE_SIZE // 2) - (PLAYER_SIZE // 2)
    start_y = (boss_room.y2 - 2) * TILE_SIZE + (TILE_SIZE // 2) - (PLAYER_SIZE // 2)
    player.x = float(start_x)
    player.y = float(start_y)
    player.rect.topleft = (start_x, start_y)
    player.charge_timer = 0
    player.charge_hit_list.clear()


def setup_boss_floor(player, floor):
    player.walk_timer = 0.0
    player.attack_pose_timer = 0.0
    player.axe_ricochet_skill.cancel_pending()
    dungeon = GameMap(BOSS_MAP_SIZE, BOSS_MAP_SIZE)
    for tile_x in range(1, BOSS_MAP_SIZE - 1):
        for tile_y in range(1, BOSS_MAP_SIZE - 1):
            dungeon.tiles[tile_x][tile_y] = False
    dungeon.update_rects()

    boss_room = RectRoom(1, 1, BOSS_ROOM_SIZE, BOSS_ROOM_SIZE, density_factor=0.0, room_type="boss")
    rooms = [boss_room]
    center_x, center_y = boss_room.center

    place_player_at_boss_start(player, boss_room)
    player.contact_damage_cooldowns.clear()
    player.damage_flash_timer = 0
    player.aiming_ranged = False
    player.aiming_axe = False
    player.has_key = False

    enemies = pygame.sprite.Group()
    boss_x = center_x * TILE_SIZE + (TILE_SIZE // 2)
    boss_y = center_y * TILE_SIZE + (TILE_SIZE // 2)
    chests = pygame.sprite.Group()
    stairs = pygame.sprite.Group()
    keys = pygame.sprite.Group()

    if floor == BOSS_FLOOR:
        enemies.add(BossEnemy(boss_x, boss_y))
    elif floor == SECOND_BOSS_FLOOR:
        boss = CloneBoss(boss_x, boss_y, boss_room)
        enemies.add(boss)
    elif floor == THIRD_BOSS_FLOOR:
        enemies.add(PincerBoss(boss_x, boss_y))

    all_sprites = pygame.sprite.Group()
    all_sprites.add(player)
    all_sprites.add(enemies)
    if floor == SECOND_BOSS_FLOOR:
        boss.spawn_clones(enemies, all_sprites)

    return dungeon, rooms, chests, enemies, stairs, keys, all_sprites


def setup_floor(player, map_width, map_height, floor=1):
    player.walk_timer = 0.0
    player.attack_pose_timer = 0.0
    player.axe_ricochet_skill.cancel_pending()
    if floor in BOSS_FLOORS:
        return setup_boss_floor(player, floor)

    dungeon, rooms = generate_dungeon(
        max_rooms=14,
        room_min_size=3,
        room_max_size=6,
        in_map_width=map_width,
        in_map_height=map_height,
    )

    start_x = rooms[0].center[0] * TILE_SIZE + (TILE_SIZE // 2) - (PLAYER_SIZE // 2)
    start_y = rooms[0].center[1] * TILE_SIZE + (TILE_SIZE // 2) - (PLAYER_SIZE // 2)
    player.x = float(start_x)
    player.y = float(start_y)
    player.rect.topleft = (start_x, start_y)
    player.charge_timer = 0
    player.charge_hit_list.clear()
    player.contact_damage_cooldowns.clear()
    player.damage_flash_timer = 0
    player.aiming_ranged = False
    player.aiming_axe = False
    player.has_key = False

    chests, chest_tiles = spawn_chests(dungeon, rooms)
    stairs = spawn_stairs(dungeon, rooms, blocked_tiles=chest_tiles)

    blocked_tiles = set(chest_tiles)
    for stair in stairs:
        blocked_tiles.add(stair.tile_pos)
    keys = spawn_key(dungeon, rooms, blocked_tiles=blocked_tiles)
    for key in keys:
        blocked_tiles.add(key.tile_pos)

    enemies = spawn_entities(dungeon, rooms, blocked_tiles=blocked_tiles, floor=floor)

    all_sprites = pygame.sprite.Group()
    all_sprites.add(player)
    all_sprites.add(chests)
    all_sprites.add(stairs)
    all_sprites.add(keys)
    all_sprites.add(enemies)

    return dungeon, rooms, chests, enemies, stairs, keys, all_sprites


def use_inventory_item(player, selected_index, all_sprites):
    if not player.inventory:
        return 0

    if selected_index >= len(player.inventory):
        return selected_index

    selected_index = max(0, min(selected_index, len(player.inventory) - 1))
    item = player.inventory.pop(selected_index)

    if item == "heal":
        heal_amount = player.max_hp * 0.5
        mp_amount = player.max_mp * 0.5
        player.hp = min(player.max_hp, player.hp + heal_amount)
        player.mp = min(player.max_mp, player.mp + mp_amount)
    elif item == "attack":
        zone = DamageZone(player.rect.centerx, player.rect.centery, player, follow_owner=True)
        all_sprites.add(zone)

    if selected_index >= len(player.inventory):
        selected_index = max(0, len(player.inventory) - 1)
    return selected_index


def draw_item_window(screen, font, player, selected_index):
    panel = pygame.Surface((220, 180))
    panel.set_alpha(210)
    panel.fill((15, 15, 15))
    screen.blit(panel, (20, 115))
    pygame.draw.rect(screen, COLOR_WHITE, (20, 115, 220, 180), 2)

    title_surf = font.render("ITEM", True, COLOR_WHITE)
    screen.blit(title_surf, (34, 128))

    if not player.inventory:
        empty_surf = font.render("empty", True, COLOR_WHITE)
        screen.blit(empty_surf, (34, 160))
        cancel_color = (255, 220, 60) if selected_index == 0 else COLOR_WHITE
        cancel_surf = font.render("cancel", True, cancel_color)
        screen.blit(cancel_surf, (34, 184))
        return

    for index, item in enumerate(player.inventory):
        color = (255, 220, 60) if index == selected_index else COLOR_WHITE
        item_surf = font.render(item, True, color)
        screen.blit(item_surf, (34, 160 + index * 24))

    cancel_index = len(player.inventory)
    cancel_color = (255, 220, 60) if selected_index == cancel_index else COLOR_WHITE
    cancel_surf = font.render("cancel", True, cancel_color)
    screen.blit(cancel_surf, (34, 160 + cancel_index * 24))


def resolve_discard_choice(player, selected_index):
    if player.pending_item is None:
        return

    if selected_index < len(player.inventory):
        player.inventory[selected_index] = player.pending_item

    player.pending_item = None


def draw_offscreen_indicator(screen, camera, sprite, color):
    screen_rect = pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
    sprite_screen_rect = camera.apply(sprite)
    if screen_rect.colliderect(sprite_screen_rect):
        return

    center_x = SCREEN_WIDTH / 2
    center_y = SCREEN_HEIGHT / 2
    target_x, target_y = sprite_screen_rect.center
    dx = target_x - center_x
    dy = target_y - center_y
    distance = math.hypot(dx, dy)
    if distance == 0:
        return

    ux = dx / distance
    uy = dy / distance
    margin = 24
    half_w = SCREEN_WIDTH / 2 - margin
    half_h = SCREEN_HEIGHT / 2 - margin
    scale = min(
        half_w / abs(dx) if dx != 0 else float("inf"),
        half_h / abs(dy) if dy != 0 else float("inf"),
    )
    tip_x = center_x + dx * scale
    tip_y = center_y + dy * scale

    size = 18
    px = -uy
    py = ux
    base_x = tip_x - ux * size
    base_y = tip_y - uy * size
    points = [
        (tip_x, tip_y),
        (base_x + px * size * 0.55, base_y + py * size * 0.55),
        (base_x - px * size * 0.55, base_y - py * size * 0.55),
    ]
    pygame.draw.polygon(screen, color, points)


def draw_discard_window(screen, font, player, selected_index):
    panel = pygame.Surface((280, 230))
    panel.set_alpha(220)
    panel.fill((15, 15, 15))
    screen.blit(panel, (20, 115))
    pygame.draw.rect(screen, COLOR_WHITE, (20, 115, 280, 230), 2)

    title_surf = font.render("FULL", True, COLOR_WHITE)
    screen.blit(title_surf, (34, 128))

    y = 160
    for index, item in enumerate(player.inventory):
        color = (255, 220, 60) if index == selected_index else COLOR_WHITE
        item_surf = font.render(f"drop {item}", True, color)
        screen.blit(item_surf, (34, y + index * 24))

    new_index = len(player.inventory)
    color = (255, 220, 60) if selected_index == new_index else COLOR_WHITE
    new_surf = font.render(f"drop new {player.pending_item}", True, color)
    screen.blit(new_surf, (34, y + new_index * 24))


def draw_boss_hp(screen, font, enemies):
    boss = next((enemy for enemy in enemies if isinstance(enemy, (BossEnemy, CloneBoss, PincerBoss))), None)
    if not boss:
        return

    bar_width = 520
    bar_height = 18
    x = (SCREEN_WIDTH - bar_width) // 2
    y = 20
    hp_ratio = max(0, boss.hp) / boss.max_hp
    fill_width = int(bar_width * hp_ratio)
    fill_color = (255, 220, 60) if hp_ratio < 0.3 else COLOR_GREEN

    pygame.draw.rect(screen, (70, 20, 20), (x, y, bar_width, bar_height))
    pygame.draw.rect(screen, fill_color, (x, y, fill_width, bar_height))
    pygame.draw.rect(screen, COLOR_WHITE, (x, y, bar_width, bar_height), 2)

    hp_surf = font.render(f"BOSS HP {max(0, int(boss.hp))}/{boss.max_hp}", True, COLOR_WHITE)
    hp_rect = hp_surf.get_rect(center=(SCREEN_WIDTH // 2, y + bar_height + 18))
    screen.blit(hp_surf, hp_rect)


def draw_action_hud(screen, player):
    """Draw weapon actions and their cooldown/unlock state at screen edge."""
    radius = 34
    spacing = 84
    bottom_margin = 24
    right_margin = 24
    center_y = SCREEN_HEIGHT - bottom_margin - radius
    start_x = SCREEN_WIDTH - right_margin - radius - spacing * 3
    key_font = pygame.font.SysFont(None, 25, bold=True)
    info_font = pygame.font.SysFont(None, 17, bold=True)

    weapon_skill = player.weapon_skills.get(
        player.equipped_weapon,
        player.weapon_skills["sword"],
    )
    if player.equipped_weapon == "axe":
        special_skill = player.axe_ricochet_skill
    elif player.equipped_weapon == "knife":
        special_skill = player.knife_volley_skill
    else:
        special_skill = player.cleave_skill

    actions = (
        ("LMB", weapon_skill, True, "ATK"),
        ("RMB", player.charge_skill, player.can_use_weapon_skill("charge"), "LV 5"),
        ("E", special_skill, player.can_use_weapon_skill("special"), "LV 8"),
        ("Q", player.q_skill, player.q_skill is not None, "BOSS"),
    )

    for index, (key_label, skill, unlocked, locked_label) in enumerate(actions):
        center = (start_x + spacing * index, center_y)
        pygame.draw.circle(screen, (24, 27, 34), center, radius)

        if unlocked:
            cooldown = max(0.0, skill.cooldown)
            ready_ratio = 1.0 if cooldown == 0 else 1.0 - max(0.0, skill.timer) / cooldown
            if getattr(skill, "active", False):
                ready_ratio = 0.0
            ready_ratio = max(0.0, min(1.0, ready_ratio))
            fill_height = round(radius * 2 * ready_ratio)
            if fill_height > 0:
                old_clip = screen.get_clip()
                fill_rect = pygame.Rect(
                    center[0] - radius,
                    center[1] + radius - fill_height,
                    radius * 2,
                    fill_height,
                )
                screen.set_clip(fill_rect.clip(old_clip))
                pygame.draw.circle(screen, (55, 185, 235), center, radius)
                screen.set_clip(old_clip)
            border_color = (185, 235, 255)
            if getattr(skill, "active", False):
                info_label = "ACTIVE"
            else:
                info_label = "READY" if skill.timer <= 0 else f"{max(0.0, skill.timer):.1f}"
        else:
            border_color = (95, 100, 110)
            info_label = locked_label

        pygame.draw.circle(screen, border_color, center, radius, 3)
        key_color = COLOR_WHITE if unlocked else (135, 140, 150)
        key_surf = key_font.render(key_label, True, key_color)
        key_rect = key_surf.get_rect(center=(center[0], center[1] - 7))
        screen.blit(key_surf, key_rect)

        info_color = (235, 250, 255) if unlocked else (175, 180, 190)
        info_surf = info_font.render(info_label, True, info_color)
        info_rect = info_surf.get_rect(center=(center[0], center[1] + 15))
        screen.blit(info_surf, info_rect)


def draw_item_pickup_message(screen, font, player):
    if player.item_pickup_message_timer <= 0 or not player.item_pickup_message:
        return

    alpha = min(255, round(player.item_pickup_message_timer / 0.3 * 255))
    text_surf = font.render(player.item_pickup_message, True, COLOR_WHITE)
    padding_x = 18
    padding_y = 9
    panel = pygame.Surface(
        (text_surf.get_width() + padding_x * 2, text_surf.get_height() + padding_y * 2),
        pygame.SRCALPHA,
    )
    panel.fill((12, 14, 20, min(210, alpha)))
    pygame.draw.rect(panel, (255, 220, 80, alpha), panel.get_rect(), 2, border_radius=8)
    text_surf.set_alpha(alpha)
    panel.blit(text_surf, (padding_x, padding_y))
    panel_rect = panel.get_rect(center=(SCREEN_WIDTH // 2, 78))
    screen.blit(panel, panel_rect)


def draw_title_screen(screen):
    screen.fill(COLOR_BLACK)
    title_font = pygame.font.SysFont(None, 80)
    prompt_font = pygame.font.SysFont(None, 36)

    title_surf = title_font.render("magical dungeon", True, COLOR_WHITE)
    title_rect = title_surf.get_rect(
        center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 110)
    )
    screen.blit(title_surf, title_rect)

    prompt_surf = prompt_font.render("space to start", True, (220, 220, 220))
    prompt_rect = prompt_surf.get_rect(
        center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50)
    )
    screen.blit(prompt_surf, prompt_rect)


def draw_weapon_select_screen(screen, selected_index):
    screen.fill(COLOR_BLACK)
    title_font = pygame.font.SysFont(None, 58)
    weapon_font = pygame.font.SysFont(None, 42)
    detail_font = pygame.font.SysFont(None, 25)

    title_surf = title_font.render("choose your weapon", True, COLOR_WHITE)
    screen.blit(
        title_surf,
        title_surf.get_rect(center=(SCREEN_WIDTH // 2, 125)),
    )

    weapon_details = {
        "sword": ("DMG 15", "RANGE 48x48", "COOLDOWN 0.4"),
        "axe": ("DMG 20", "RANGE 64x102", "COOLDOWN 1.2"),
        "knife": ("DMG 10", "RANGE 64x32", "COOLDOWN 0.15"),
    }
    spacing = 300
    start_x = SCREEN_WIDTH // 2 - spacing

    for index, weapon in enumerate(STARTING_WEAPONS):
        center_x = start_x + index * spacing
        selected = index == selected_index
        color = (255, 220, 60) if selected else COLOR_WHITE

        panel_rect = pygame.Rect(0, 0, 280, 260)
        panel_rect.center = (center_x, SCREEN_HEIGHT // 2)
        pygame.draw.rect(screen, (35, 35, 45), panel_rect)
        pygame.draw.rect(screen, color, panel_rect, 4 if selected else 2)

        name_surf = weapon_font.render(weapon.upper(), True, color)
        screen.blit(name_surf, name_surf.get_rect(center=(center_x, panel_rect.top + 50)))

        for line_index, detail in enumerate(weapon_details[weapon]):
            detail_surf = detail_font.render(detail, True, COLOR_WHITE)
            screen.blit(
                detail_surf,
                detail_surf.get_rect(
                    center=(center_x, panel_rect.top + 115 + line_index * 38)
                ),
            )

    prompt_surf = detail_font.render(
        "ARROW / WASD to select    SPACE to start",
        True,
        (220, 220, 220),
    )
    screen.blit(
        prompt_surf,
        prompt_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 105)),
    )


def get_rare_reward_options(player):
    other_weapons = [
        weapon for weapon in STARTING_WEAPONS
        if weapon != player.equipped_weapon
    ]
    return other_weapons + [player.pending_rare_reward or "rare_skill"]


def resolve_rare_reward(player, selected_index):
    options = get_rare_reward_options(player)
    selected_reward = options[selected_index % len(options)]
    if selected_reward in ("rare_skill", "barrier"):
        player.q_skill = player.barrier_skill if selected_reward == "barrier" else player.ranged_skill
        player.aiming_ranged = False
    else:
        player.equipped_weapon = selected_reward
    player.pending_rare_reward = False


def draw_rare_reward_screen(screen, player, selected_index):
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 225))
    screen.blit(overlay, (0, 0))

    title_font = pygame.font.SysFont(None, 58)
    reward_font = pygame.font.SysFont(None, 38)
    detail_font = pygame.font.SysFont(None, 25)
    title_surf = title_font.render("choose a rare reward", True, COLOR_WHITE)
    screen.blit(
        title_surf,
        title_surf.get_rect(center=(SCREEN_WIDTH // 2, 125)),
    )

    options = get_rare_reward_options(player)
    reward_details = {
        "sword": ("EQUIP SWORD", "Balanced melee weapon"),
        "axe": ("EQUIP AXE", "Heavy and wide attacks"),
        "knife": ("EQUIP KNIFE", "Fast close-range attacks"),
        "rare_skill": ("ARCANE BLAST", "Unlock Q: 70 DMG / RANGE 120"),
        "barrier": ("BARRIER", "Replace Q / 50 MP / 10s CD"),
    }
    spacing = 300
    start_x = SCREEN_WIDTH // 2 - spacing

    for index, reward in enumerate(options):
        center_x = start_x + index * spacing
        selected = index == selected_index
        color = (255, 220, 60) if selected else COLOR_WHITE
        panel_rect = pygame.Rect(0, 0, 280, 230)
        panel_rect.center = (center_x, SCREEN_HEIGHT // 2)
        pygame.draw.rect(screen, (35, 35, 55), panel_rect)
        pygame.draw.rect(screen, color, panel_rect, 4 if selected else 2)

        name, detail = reward_details[reward]
        if reward == "barrier":
            effect = detail_font.render("5s: Block touch / Reflect x1.5", True, COLOR_WHITE)
            screen.blit(effect, effect.get_rect(center=(center_x, panel_rect.top + 178)))
        name_surf = reward_font.render(name, True, color)
        detail_surf = detail_font.render(detail, True, COLOR_WHITE)
        screen.blit(
            name_surf,
            name_surf.get_rect(center=(center_x, panel_rect.top + 72)),
        )
        screen.blit(
            detail_surf,
            detail_surf.get_rect(center=(center_x, panel_rect.top + 145)),
        )

    prompt_surf = detail_font.render(
        "ARROW / WASD to select    SPACE to confirm",
        True,
        (220, 220, 220),
    )
    screen.blit(
        prompt_surf,
        prompt_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 105)),
    )


def reset_player_run(player):
    player.walk_timer = 0.0
    player.attack_pose_timer = 0.0
    player.level = 1
    player.exp = 0
    player.exp_to_next = player.LEVEL_EXP_THRESHOLDS[2]
    player.max_hp = 100
    player.max_mp = 100
    player.attack_multiplier = 1.0
    player.speed_multiplier = 1.0
    player.refresh_weapon_skill_unlocks()
    player.equipped_weapon = "sword"
    player.hp = player.max_hp
    player.mp = player.max_mp
    player.inventory.clear()
    player.pending_item = None
    player.item_pickup_message = ""
    player.item_pickup_message_timer = 0
    player.notification_queue.clear()
    player.pending_rare_reward = False
    player.q_skill = None
    player.barrier_skill.timer = player.ranged_skill.timer = 0
    player.invincible_timer = 0
    player.damage_flash_timer = 0
    player.contact_damage_cooldowns.clear()
    player.charge_timer = 0
    player.axe_ricochet_skill.cancel_pending()
    player.axe_ricochet_skill.timer = 0
    player.aiming_ranged = False
    player.aiming_axe = False
    player.has_key = False
    player.facing = "right"
    player.update_appearance()


def draw_game_clear_screen(screen):
    screen.fill(COLOR_BLACK)
    title_font = pygame.font.SysFont(None, 88)
    detail_font = pygame.font.SysFont(None, 32)
    center_x = SCREEN_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2
    for label, font, color, offset_y in (
        ("GAME CLEAR", title_font, (255, 220, 80), -60),
        ("Floor 10 boss defeated", detail_font, COLOR_WHITE, 4),
        ("SPACE to continue  /  ESC to return to title", detail_font, COLOR_GRAY, 72),
    ):
        image = font.render(label, True, color)
        screen.blit(image, image.get_rect(center=(center_x, center_y + offset_y)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Real-Time Action Roguelike")
    clock = pygame.time.Clock()
    ui_font = pygame.font.SysFont(None, 24)

    map_width = 40
    map_height = 40

    player = Player(0, 0)
    floor = 1
    dungeon, rooms, chests, enemies, stairs, keys, all_sprites = setup_floor(player, map_width, map_height, floor)

    camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)

    title_screen = True
    weapon_select_screen = False
    selected_weapon_index = 0
    game_over = False
    game_clear = False
    boss_defeat_effect = None
    game_over_timer = 0
    item_window_open = False
    selected_item_index = 0
    discard_window_open = False
    selected_discard_index = 0
    rare_reward_screen = False
    selected_rare_reward_index = 0
    f1_hold_timer = 0
    f2_hold_timer = 0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        player.advance_notification(dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and boss_defeat_effect is None:
                if event.key == pygame.K_ESCAPE:
                    if game_clear:
                        game_clear = False
                        title_screen = True
                    elif rare_reward_screen:
                        pass
                    elif discard_window_open:
                        player.pending_item = None
                        discard_window_open = False
                    elif item_window_open:
                        item_window_open = False
                    elif weapon_select_screen:
                        weapon_select_screen = False
                        title_screen = True
                    else:
                        running = False
                elif event.key == pygame.K_SPACE:
                    if game_clear:
                        game_clear = False
                    elif title_screen:
                        title_screen = False
                        weapon_select_screen = True
                        selected_weapon_index = 0
                    elif weapon_select_screen:
                        weapon_select_screen = False
                        game_over = False
                        game_over_timer = 0
                        floor = 1
                        item_window_open = False
                        discard_window_open = False
                        selected_item_index = 0
                        selected_discard_index = 0
                        reset_player_run(player)
                        f2_hold_timer = 0
                        player.equipped_weapon = STARTING_WEAPONS[selected_weapon_index]
                        dungeon, rooms, chests, enemies, stairs, keys, all_sprites = setup_floor(player, map_width, map_height, floor)
                    elif game_over:
                        pass
                    elif rare_reward_screen:
                        resolve_rare_reward(player, selected_rare_reward_index)
                        rare_reward_screen = False
                    elif discard_window_open:
                        resolve_discard_choice(player, selected_discard_index)
                        discard_window_open = False
                    elif item_window_open:
                        if selected_item_index < len(player.inventory):
                            selected_item_index = use_inventory_item(player, selected_item_index, all_sprites)
                        item_window_open = False
                    elif floor in BOSS_FLOORS:
                        item_window_open = False
                    else:
                        item_window_open = True
                        selected_item_index = min(selected_item_index, len(player.inventory))
                elif weapon_select_screen and event.key in (
                    pygame.K_LEFT,
                    pygame.K_a,
                    pygame.K_UP,
                    pygame.K_w,
                ):
                    selected_weapon_index = (
                        selected_weapon_index - 1
                    ) % len(STARTING_WEAPONS)
                elif weapon_select_screen and event.key in (
                    pygame.K_RIGHT,
                    pygame.K_d,
                    pygame.K_DOWN,
                    pygame.K_s,
                ):
                    selected_weapon_index = (
                        selected_weapon_index + 1
                    ) % len(STARTING_WEAPONS)
                elif rare_reward_screen and event.key in (
                    pygame.K_LEFT,
                    pygame.K_a,
                    pygame.K_UP,
                    pygame.K_w,
                ):
                    selected_rare_reward_index = (
                        selected_rare_reward_index - 1
                    ) % len(get_rare_reward_options(player))
                elif rare_reward_screen and event.key in (
                    pygame.K_RIGHT,
                    pygame.K_d,
                    pygame.K_DOWN,
                    pygame.K_s,
                ):
                    selected_rare_reward_index = (
                        selected_rare_reward_index + 1
                    ) % len(get_rare_reward_options(player))
                elif discard_window_open and event.key in (pygame.K_UP, pygame.K_w):
                    option_count = len(player.inventory) + 1
                    selected_discard_index = (selected_discard_index - 1) % option_count
                elif discard_window_open and event.key in (pygame.K_DOWN, pygame.K_s):
                    option_count = len(player.inventory) + 1
                    selected_discard_index = (selected_discard_index + 1) % option_count
                elif item_window_open and event.key in (pygame.K_UP, pygame.K_w):
                    option_count = len(player.inventory) + 1
                    selected_item_index = (selected_item_index - 1) % option_count
                elif item_window_open and event.key in (pygame.K_DOWN, pygame.K_s):
                    option_count = len(player.inventory) + 1
                    selected_item_index = (selected_item_index + 1) % option_count

        if (
            not title_screen
            and not weapon_select_screen
            and not game_over
            and not game_clear
            and player.hp <= 0
        ):
            game_over = True
            game_over_timer = 0

        if game_over:
            game_over_timer += dt
            if game_over_timer >= GAME_OVER_RETURN_DELAY:
                title_screen = True
                weapon_select_screen = False
                game_over = False
                game_over_timer = 0
                item_window_open = False
                discard_window_open = False
                rare_reward_screen = False

        if boss_defeat_effect is not None:
            all_sprites.update(
                dt,
                game_map=dungeon,
                camera=camera,
                player=player,
                enemies=enemies,
                all_sprites=all_sprites,
                boss_defeat=True,
            )
            camera.update(player)
            if boss_defeat_effect.update(dt):
                boss_defeat_effect = None
                place_player_at_boss_start(player, rooms[0])
                camera.update(player)
                stairs.add(Stairs(BOSS_CENTER_TILE, BOSS_CENTER_TILE))
                all_sprites.add(stairs)
                if floor in (BOSS_FLOOR, SECOND_BOSS_FLOOR):
                    reward = "barrier" if floor == SECOND_BOSS_FLOOR else "rare_skill"
                    chests.add(RareChest(BOSS_CENTER_TILE, BOSS_CENTER_TILE + 1, reward))
                    all_sprites.add(chests)
                    game_clear = floor == BOSS_FLOOR

        if (
            not title_screen
            and not weapon_select_screen
            and not game_over
            and not game_clear
            and boss_defeat_effect is None
        ):
            if floor in BOSS_FLOORS:
                item_window_open = False
                discard_window_open = False

            keys_pressed = pygame.key.get_pressed()
            if keys_pressed[pygame.K_F1]:
                previous_hold = f1_hold_timer
                f1_hold_timer += dt
                if previous_hold < 1.0 <= f1_hold_timer:
                    floor = (floor // BOSS_FLOOR_INTERVAL + 1) * BOSS_FLOOR_INTERVAL
                    item_window_open = False
                    discard_window_open = False
                    rare_reward_screen = False
                    selected_item_index = 0
                    selected_discard_index = 0
                    player.pending_item = None
                    player.pending_rare_reward = False
                    dungeon, rooms, chests, enemies, stairs, keys, all_sprites = setup_floor(player, map_width, map_height, floor)
                    camera.update(player)
            else:
                f1_hold_timer = 0

            mx, my = pygame.mouse.get_pos()
            mouse_world_pos = (mx - camera.camera.x, my - camera.camera.y)

            if keys_pressed[pygame.K_F2]:
                f2_hold_timer += dt
                if f2_hold_timer >= 1.0 and player.level < player.MAX_LEVEL:
                    max_exp = player.LEVEL_EXP_THRESHOLDS[player.MAX_LEVEL]
                    player.gain_exp(max_exp - player.exp)
            else:
                f2_hold_timer = 0

            if player.pending_item is not None and not discard_window_open:
                item_window_open = False
                discard_window_open = True
                selected_discard_index = 0

            if not item_window_open and not discard_window_open and not rare_reward_screen:
                boss = next(iter(enemies), None) if floor in BOSS_FLOORS else None
                update_context = dict(
                    game_map=dungeon,
                    camera=camera,
                    player=player,
                    enemies=enemies,
                    all_sprites=all_sprites,
                    mouse_world_pos=mouse_world_pos,
                    item_window_open=item_window_open,
                )
                if boss is None:
                    all_sprites.update(dt, **update_context)
                else:
                    # Stop the frame at the fatal hit so remaining attacks cannot land.
                    for sprite in all_sprites.sprites():
                        if not sprite.alive():
                            continue
                        sprite.update(dt, **update_context)
                        if not boss.alive():
                            break
                if player.pending_rare_reward:
                    item_window_open = False
                    discard_window_open = False
                    rare_reward_screen = True
                    selected_rare_reward_index = 0
                elif player.pending_item is not None:
                    item_window_open = False
                    discard_window_open = True
                    selected_discard_index = 0
                elif pygame.sprite.spritecollideany(player, stairs) and player.has_key:
                    floor += 1
                    item_window_open = False
                    discard_window_open = False
                    selected_item_index = 0
                    selected_discard_index = 0
                    player.pending_item = None
                    dungeon, rooms, chests, enemies, stairs, keys, all_sprites = setup_floor(player, map_width, map_height, floor)
                elif boss is not None and not boss.alive():
                    for sprite in all_sprites:
                        if isinstance(sprite, (BossProjectile, BossDamageZone, BossClone, CloneShooter)):
                            sprite.kill()
                    if player.hp > 0:
                        boss_defeat_effect = BossDefeatEffect(boss)
                elif floor in BOSS_FLOORS and pygame.sprite.spritecollideany(player, stairs):
                    floor += 1
                    item_window_open = False
                    discard_window_open = False
                    selected_item_index = 0
                    selected_discard_index = 0
                    player.pending_item = None
                    dungeon, rooms, chests, enemies, stairs, keys, all_sprites = setup_floor(player, map_width, map_height, floor)

            camera.update(player)

        if title_screen or weapon_select_screen or game_over:
            f2_hold_timer = 0

        if title_screen:
            draw_title_screen(screen)
            pygame.display.flip()
            continue

        if weapon_select_screen:
            draw_weapon_select_screen(screen, selected_weapon_index)
            pygame.display.flip()
            continue

        if game_clear:
            draw_game_clear_screen(screen)
            pygame.display.flip()
            continue

        screen.fill(COLOR_BLACK)
        render_camera = camera
        if boss_defeat_effect is not None:
            render_camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
            render_camera.update(boss_defeat_effect)
        dungeon.draw(screen, render_camera)

        for sprite in all_sprites:
            draw_rect = render_camera.apply(sprite)
            if sprite is player:
                draw_rect = sprite.image.get_rect(center=draw_rect.center)
            screen.blit(sprite.image, draw_rect)

        if player.barrier_skill.protecting:
            center = render_camera.apply(player).center
            radius = player.barrier_skill.RADIUS
            pygame.draw.circle(screen, (65, 185, 255), center, radius, 3)
            pygame.draw.circle(screen, (220, 250, 255), center, radius - 3, 1)

        if boss_defeat_effect is not None:
            boss_defeat_effect.draw(screen, render_camera)
            pygame.display.flip()
            continue

        for stair in stairs:
            draw_offscreen_indicator(screen, camera, stair, (150, 150, 150))
        for key in keys:
            draw_offscreen_indicator(screen, camera, key, (255, 220, 60))

        if getattr(player, "aiming_ranged", False):
            start_screen = camera.apply(player).center
            end_screen = pygame.mouse.get_pos()
            pygame.draw.line(screen, (255, 200, 50), start_screen, end_screen, 3)

        if player.aiming_axe:
            start_screen = camera.apply(player).center
            pygame.draw.line(screen, (255, 170, 45), start_screen, pygame.mouse.get_pos(), 3)

        pygame.draw.rect(screen, COLOR_RED, (20, 20, 200, 20))
        if player.hp > 0:
            hp_width = int((player.hp / player.max_hp) * 200)
            pygame.draw.rect(screen, COLOR_GREEN, (20, 20, hp_width, 20))
        hp_surf = ui_font.render(f"HP {int(player.hp)}/{player.max_hp}", True, COLOR_WHITE)
        screen.blit(hp_surf, (230, 18))

        pygame.draw.rect(screen, (0, 0, 100), (20, 45, 200, 10))
        if player.mp > 0:
            mp_width = int((player.mp / player.max_mp) * 200)
            pygame.draw.rect(screen, (0, 200, 255), (20, 45, mp_width, 10))
        mp_surf = ui_font.render(f"MP {int(player.mp)}/{player.max_mp}", True, COLOR_WHITE)
        screen.blit(mp_surf, (230, 37))

        exp_width = int((player.exp / player.exp_to_next) * 200)
        pygame.draw.rect(screen, (70, 60, 20), (20, 65, 200, 10))
        pygame.draw.rect(screen, (255, 220, 80), (20, 65, exp_width, 10))
        level_surf = ui_font.render(f"LV {player.level}  EXP {player.exp}/{player.exp_to_next}", True, COLOR_WHITE)
        screen.blit(level_surf, (20, 80))
        floor_surf = ui_font.render(f"FLOOR {floor}", True, COLOR_WHITE)
        screen.blit(floor_surf, (20, 104))
        key_text = "YES" if player.has_key else "NO"
        key_surf = ui_font.render(f"KEY {key_text}", True, (255, 220, 80) if player.has_key else COLOR_WHITE)
        screen.blit(key_surf, (20, 128))
        weapon_surf = ui_font.render(
            f"WEAPON {player.equipped_weapon.upper()}",
            True,
            COLOR_WHITE,
        )
        screen.blit(weapon_surf, (20, 152))
        draw_action_hud(screen, player)
        draw_item_pickup_message(screen, ui_font, player)

        if floor in BOSS_FLOORS:
            draw_boss_hp(screen, ui_font, enemies)

        if item_window_open:
            draw_item_window(screen, ui_font, player, selected_item_index)
        if discard_window_open:
            draw_discard_window(screen, ui_font, player, selected_discard_index)
        if rare_reward_screen:
            draw_rare_reward_screen(screen, player, selected_rare_reward_index)

        if game_over:
            font = pygame.font.SysFont(None, 64)
            text_surf = font.render("GAME OVER", True, COLOR_RED)
            text_rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            panel = pygame.Surface((text_rect.width + 40, text_rect.height + 40))
            panel.set_alpha(180)
            panel.fill((0, 0, 0))
            screen.blit(panel, panel.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))
            screen.blit(text_surf, text_rect)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

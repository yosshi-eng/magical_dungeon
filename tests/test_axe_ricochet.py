import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from enemy import Enemy
from main import draw_action_hud, reset_player_run, setup_floor
from player import Player
from settings import SCREEN_HEIGHT, SCREEN_WIDTH


class AxeRicochetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.player = Player(100, 100)
        self.player.equipped_weapon = "axe"
        self.skill = self.player.axe_ricochet_skill
        self.sprites = pygame.sprite.Group(self.player)

    def fire(self, target=(1000, 116)):
        self.assertTrue(self.skill.use(self.player, target, all_sprites=self.sprites))
        return self.skill.projectile

    def test_damage_matches_main_weapon_and_collision_size(self):
        self.player.gain_exp(10000)
        enemy = Enemy(150, 100)
        enemy.hp = 1000
        enemies = pygame.sprite.Group(enemy)
        self.sprites.add(enemy)
        self.player.weapon_skills["axe"].execute(
            self.player, (1000, 116), enemies=enemies, all_sprites=self.sprites,
        )
        melee_damage = 1000 - enemy.hp
        projectile = self.fire()
        projectile.update(.1, enemies=enemies, all_sprites=self.sprites)
        self.assertEqual(1000 - melee_damage - enemy.hp, melee_damage)
        self.assertEqual(melee_damage, 60)
        self.assertEqual(projectile.rect.size, self.player.rect.size)

    def test_cooldown_starts_after_five_second_lifetime(self):
        projectile = self.fire()
        self.assertEqual(self.player.mp, 60)
        self.skill.update(4.9)
        projectile.update(4.9)
        self.assertTrue(self.skill.active)
        self.assertEqual(self.skill.timer, 0)
        self.assertFalse(self.skill.use(self.player, (1000, 116), all_sprites=self.sprites))
        self.assertEqual(self.player.mp, 60)
        projectile.update(.11)
        self.assertFalse(projectile.alive())
        self.assertFalse(self.skill.active)
        self.assertEqual(self.skill.timer, 5)
        self.skill.update(4.9)
        self.assertFalse(self.skill.use(self.player, (1000, 116), all_sprites=self.sprites))
        self.skill.update(.11)
        self.assertTrue(self.skill.use(self.player, (1000, 116), all_sprites=self.sprites))

    def test_wall_bounce_on_both_axes_and_corner(self):
        for target, wall, component in (
            ((1000, 116), pygame.Rect(200, 0, 64, 720), "vx"),
            ((116, 1000), pygame.Rect(0, 200, 1280, 64), "vy"),
        ):
            with self.subTest(component=component):
                self.skill.cancel_pending()
                self.skill.timer = 0
                self.player.mp = 100
                projectile = self.fire(target)
                projectile.update(.25, game_map=SimpleNamespace(rects=[wall]))
                self.assertLess(getattr(projectile, component), 0)
                self.assertFalse(projectile.rect.colliderect(wall))
        self.skill.cancel_pending()
        self.skill.timer = 0
        self.player.mp = 100
        projectile = self.fire((1000, 1000))
        walls = [pygame.Rect(200, 0, 64, 720), pygame.Rect(0, 200, 1280, 64)]
        projectile.update(.3, game_map=SimpleNamespace(rects=walls))
        self.assertLess(projectile.vx, 0)
        self.assertLess(projectile.vy, 0)
        self.assertFalse(any(projectile.rect.colliderect(w) for w in walls))

    def test_all_screen_edges_with_camera_offset(self):
        for position, target, axis, sign in (
            ((1350, 700), (2000, 700), "vx", -1),
            ((130, 700), (-1000, 700), "vx", 1),
            ((700, 940), (700, 2000), "vy", -1),
            ((700, 270), (700, -1000), "vy", 1),
        ):
            with self.subTest(position=position):
                self.skill.cancel_pending()
                self.skill.timer = 0
                self.player.mp = 100
                self.player.rect.center = position
                projectile = self.fire(target)
                camera = SimpleNamespace(camera=pygame.Rect(-100, -250, 1280, 720))
                projectile.update(.1, camera=camera)
                self.assertGreater(getattr(projectile, axis) * sign, 0)
                self.assertTrue(pygame.Rect(100, 250, 1280, 720).contains(projectile.rect))

    def test_contact_does_not_damage_every_frame_but_can_hit_again(self):
        enemy = Enemy(110, 100)
        enemy.hp = 1000
        enemies = pygame.sprite.Group(enemy)
        projectile = self.fire()
        projectile.update(.001, enemies=enemies)
        projectile.update(.001, enemies=enemies)
        self.assertEqual(enemy.hp, 980)
        projectile.update(.2, enemies=enemies)
        projectile.vx = -abs(projectile.vx)
        projectile.update(.2, enemies=enemies)
        self.assertEqual(enemy.hp, 960)
        self.assertTrue(projectile.alive())

    def test_invalid_cast_does_not_consume_mp(self):
        self.assertFalse(self.skill.use(self.player, None, all_sprites=self.sprites))
        self.assertFalse(self.skill.use(self.player, (1000, 116)))
        self.assertEqual(self.player.mp, 100)
        self.player.mp = 39
        self.assertFalse(self.skill.use(self.player, (1000, 116), all_sprites=self.sprites))
        self.assertEqual(self.player.mp, 39)

    def test_floor_change_cancels_projectile_and_new_run_resets_cooldown(self):
        projectile = self.fire()
        setup_floor(self.player, 40, 40, floor=10)
        self.assertFalse(projectile.alive())
        self.assertFalse(self.skill.active)
        self.assertEqual(self.skill.timer, 5)
        reset_player_run(self.player)
        self.assertEqual(self.skill.timer, 0)

    def test_e_hold_aims_and_release_fires_toward_latest_cursor(self):
        self.player.gain_exp(2500)
        class PressedKeys:
            pressed = set()
            def __getitem__(self, key):
                return key in self.pressed
        keys = PressedKeys()
        with patch("pygame.key.get_pressed", return_value=keys), patch(
            "pygame.mouse.get_pressed", return_value=(False, False, False),
        ):
            def update(target):
                self.player.update(.1, mouse_world_pos=target, all_sprites=self.sprites)
                # Pygame supplies a new snapshot each frame.
                self.player.prev_keys = dict.fromkeys(keys.pressed, True)
                class Snapshot(dict):
                    def __getitem__(self, key):
                        return self.get(key, False)
                self.player.prev_keys = Snapshot(self.player.prev_keys)
            keys.pressed = {pygame.K_e, pygame.K_d}
            old_x = self.player.x
            update((1000, 116))
            self.assertTrue(self.player.aiming_axe)
            self.assertFalse(self.skill.active)
            self.assertEqual(self.player.mp, self.player.max_mp)
            self.assertAlmostEqual(self.player.x - old_x, 26)
            update((1000, 116))
            self.assertFalse(self.skill.active)
            keys.pressed = set()
            update((self.player.rect.centerx, 1000))
            self.assertFalse(self.player.aiming_axe)
            self.assertTrue(self.skill.active)
            self.assertEqual(self.skill.projectile.vx, 0)
            self.assertGreater(self.skill.projectile.vy, 0)
            self.assertEqual(self.player.mp, self.player.max_mp - 40)
            projectile = self.skill.projectile
            update((0, 0))
            self.assertIs(self.skill.projectile, projectile)
            keys.pressed = {pygame.K_e}
            update((0, 0))
            self.assertFalse(self.player.aiming_axe)
        draw_action_hud(pygame.display.get_surface(), self.player)

    def test_axe_aim_is_cancelled_on_floor_change_or_reset(self):
        self.player.aiming_axe = True
        setup_floor(self.player, 40, 40, floor=10)
        self.assertFalse(self.player.aiming_axe)
        self.player.aiming_axe = True
        reset_player_run(self.player)
        self.assertFalse(self.player.aiming_axe)


if __name__ == "__main__":
    unittest.main()

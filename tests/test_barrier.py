import os
import unittest
from collections import defaultdict
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from chest import RareChest
from enemy import BossProjectile, Enemy, EnemyProjectile, PincerProjectile
from main import get_rare_reward_options, reset_player_run, resolve_rare_reward
from player import Player


class BarrierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.player = Player(100, 100)
        self.player.q_skill = self.player.barrier_skill

    def test_reward_and_q(self):
        p = self.player
        for reward, skill in (("rare_skill", p.ranged_skill), ("barrier", p.barrier_skill)):
            chest = RareChest(1, 1, reward)
            chest.rect.center = p.rect.center
            chest.update(player=p)
            self.assertEqual(get_rare_reward_options(p)[2], reward)
            resolve_rare_reward(p, 2)
            self.assertIs(p.q_skill, skill)
        p.prev_keys = defaultdict(bool)
        with patch("pygame.key.get_pressed", return_value=defaultdict(bool, {pygame.K_q: True})):
            p.update(0)
        self.assertEqual(p.mp, 50)
        self.assertTrue(p.barrier_skill.protecting)
        self.assertFalse(p.aiming_ranged)
        reset_player_run(p)
        self.assertIsNone(p.q_skill)
        self.assertFalse(p.barrier_skill.protecting)

    def test_contact_and_timers(self):
        p = self.player
        p.mp = 49
        self.assertFalse(p.q_skill.use(p))
        p.mp = 100
        self.assertTrue(p.q_skill.use(p))
        p.q_skill.update(4.9)
        self.assertFalse(p.take_contact_damage(self, 10))
        p.q_skill.update(0.1)
        self.assertTrue(p.take_contact_damage(self, 10))
        self.assertEqual(p.hp, 90)
        self.assertFalse(p.q_skill.use(p))
        p.q_skill.update(5)
        self.assertTrue(p.q_skill.use(p))

    def test_reflection_damage_ignores_attack_multiplier(self):
        p = self.player
        p.attack_multiplier = 3
        p.q_skill.use(p)
        x, y = p.rect.center
        for shot, damage in ((EnemyProjectile(x-36, y, x, y), 12),
                             (BossProjectile(x-36, y, 260, 0), 30),
                             (BossProjectile(x-36, y, 260, 0, 40), 60)):
            speed = shot.vx
            shot.update(0, player=p)
            self.assertEqual(shot.vx, -speed)
            enemy = Enemy(x-80, y-16)
            enemy.hp = 100
            shot.update(28/speed, player=p, enemies=[enemy])
            self.assertEqual(enemy.hp, 100-damage)
            self.assertEqual(p.hp, 100)

    def test_curve_reverses_tangent_then_travels_straight(self):
        p = self.player
        p.q_skill.use(p)
        x, y = p.rect.center
        for bend in ("left", "right", -80, 80):
            shot = PincerProjectile(x-180, y, 240, 0, 0.75, bend)
            reference = PincerProjectile(x-180, y, 240, 0, 0.75, bend)
            reference.update(0.65)
            shot.update(0.65, player=p)
            self.assertEqual((shot.vx, shot.vy), (-reference.vx, -reference.vy))
            shot.update(0.1, player=p)
            self.assertAlmostEqual(shot.x, reference.x - reference.vx * 0.1)
            self.assertAlmostEqual(shot.y, reference.y - reference.vy * 0.1)

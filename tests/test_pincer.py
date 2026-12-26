import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pygame

from enemy import PincerBoss


class PincerTests(unittest.TestCase):
    def test_shot_count_at_health_thresholds(self):
        player = SimpleNamespace(rect=pygame.Rect(384, 284, 32, 32))
        for bend in PincerBoss.BENDS:
            boss = PincerBoss(100, 100)
            for hp, count in ((500, 2), (334, 2), (333, 3), (167, 3), (166, 4), (1, 4)):
                boss.take_damage(boss.hp - hp)
                shots = pygame.sprite.Group()
                with patch("enemy.random.choice", return_value=bend):
                    boss.update(boss.shot_timer, player=player, all_sprites=shots)
                self.assertEqual(len(shots), count)
                offsets = [pygame.Vector2(s.x, s.y) - player.rect.center for s in shots]
                for offset in offsets:
                    self.assertAlmostEqual(offset.length(), 180)
                for a, b in zip(offsets, offsets[1:]):
                    self.assertAlmostEqual(a.angle_to(b) % 360, 360 / count)
                shots.update(0.75)
                for shot in shots:
                    self.assertEqual(shot.rect.center, player.rect.center)

    def test_pair_symmetry_and_target(self):
        player = SimpleNamespace(rect=pygame.Rect(384, 284, 32, 32))
        for bend in PincerBoss.BENDS:
            with patch("enemy.random.uniform", return_value=0.5) as interval:
                boss = PincerBoss(100, 100)
                interval.assert_called_once_with(0.5, 1.3)
            for horizontal, delay in ((True, 0.5), (False, 1.3)):
                shots = pygame.sprite.Group()
                with patch("enemy.random.choice", return_value=bend) as choose:
                    boss.update(delay - 0.01, player=player, all_sprites=shots)
                    self.assertEqual(len(shots), 0)
                    with patch("enemy.random.uniform", return_value=1.3) as interval:
                        boss.update(0.01, player=player, all_sprites=shots)
                        interval.assert_called_once_with(0.5, 1.3)
                    choose.assert_called_once_with(boss.BENDS)
                a, b = shots
                start = pygame.Vector2(a.x, a.y)
                for frame in range(1, 101):
                    shots.update(1 / 120)
                    self.assertAlmostEqual(a.x + b.x, 800)
                    self.assertAlmostEqual(a.y + b.y, 600)
                    if frame == 1 and bend in ("left", "right"):
                        delta = pygame.Vector2(a.x, a.y) - start
                        self.assertLess(abs(delta.y if horizontal else delta.x), 0.05)
                    if frame == 100 and bend in ("left", "right"):
                        self.assertAlmostEqual(a.x if horizontal else a.y, 400 if horizontal else 300)
                        travel = a.y - 300 if horizontal else 400 - a.x
                        self.assertGreater(travel if bend == "right" else -travel, 20)
                    if frame == 45 and isinstance(bend, int):
                        self.assertAlmostEqual(a.y - 300 if horizontal else 400 - a.x, bend)
                    if frame == 90:
                        self.assertEqual(a.rect.center, player.rect.center)
                        self.assertEqual(b.rect.center, player.rect.center)

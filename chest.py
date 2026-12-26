import pygame
import random
from settings import TILE_SIZE


class Chest(pygame.sprite.Sprite):
    def __init__(self, tile_x, tile_y):
        super().__init__()
        self.tile_pos = (tile_x, tile_y)

        size = 32
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (120, 70, 25), (2, 8, 28, 20))
        pygame.draw.rect(self.image, (170, 105, 35), (2, 4, 28, 12))
        pygame.draw.rect(self.image, (240, 200, 70), (13, 14, 6, 8))
        pygame.draw.rect(self.image, (70, 40, 20), (2, 8, 28, 20), 2)

        self.rect = self.image.get_rect()
        self.rect.center = (
            tile_x * TILE_SIZE + TILE_SIZE // 2,
            tile_y * TILE_SIZE + TILE_SIZE // 2,
        )
        self.opened = False

    def update(self, *args, **kwargs):
        if self.opened:
            return

        player = kwargs.get('player')
        if not player or not self.rect.colliderect(player.rect):
            return

        self.opened = True
        item = "heal" if random.random() < 0.7 else "attack"

        if len(player.inventory) < player.max_inventory:
            player.inventory.append(item)
        else:
            player.pending_item = item

        item_name = item.replace("_", " ").title()
        item_count = min(len(player.inventory), player.max_inventory)
        player.show_notification(f"{item_name} {item_count}/{player.max_inventory}")

        self.kill()


class RareChest(pygame.sprite.Sprite):
    """Boss reward chest that opens the rare reward selection screen."""

    def __init__(self, tile_x, tile_y, reward="rare_skill"):
        super().__init__()
        self.reward = reward
        self.tile_pos = (tile_x, tile_y)

        size = 40
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (75, 82, 95), (2, 10, 36, 26))
        pygame.draw.rect(self.image, (185, 195, 210), (2, 5, 36, 15))
        pygame.draw.rect(self.image, (235, 240, 250), (16, 17, 8, 10))
        pygame.draw.rect(self.image, (110, 120, 140), (2, 10, 36, 26), 2)
        pygame.draw.rect(self.image, (245, 250, 255), (2, 5, 36, 31), 2)

        self.rect = self.image.get_rect()
        self.rect.center = (
            tile_x * TILE_SIZE + TILE_SIZE // 2,
            tile_y * TILE_SIZE + TILE_SIZE // 2,
        )
        self.opened = False

    def update(self, *args, **kwargs):
        if self.opened:
            return

        player = kwargs.get("player")
        if not player or not self.rect.colliderect(player.rect):
            return

        self.opened = True
        player.pending_rare_reward = self.reward
        self.kill()

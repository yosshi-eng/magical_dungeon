import pygame
from settings import TILE_SIZE


class Stairs(pygame.sprite.Sprite):
    def __init__(self, tile_x, tile_y):
        super().__init__()
        self.tile_pos = (tile_x, tile_y)

        size = 36
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (40, 40, 45), (3, 4, 30, 28))
        for index in range(5):
            y = 7 + index * 5
            pygame.draw.rect(self.image, (170, 170, 150), (6 + index * 2, y, 24 - index * 3, 3))
        pygame.draw.rect(self.image, (230, 220, 120), (3, 4, 30, 28), 2)

        self.rect = self.image.get_rect()
        self.rect.center = (
            tile_x * TILE_SIZE + TILE_SIZE // 2,
            tile_y * TILE_SIZE + TILE_SIZE // 2,
        )

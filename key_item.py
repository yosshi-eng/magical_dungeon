import pygame
from settings import TILE_SIZE


class Key(pygame.sprite.Sprite):
    def __init__(self, tile_x, tile_y):
        super().__init__()
        self.tile_pos = (tile_x, tile_y)

        size = 28
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (245, 210, 70), (9, 10), 6, 3)
        pygame.draw.rect(self.image, (245, 210, 70), (14, 9, 11, 4))
        pygame.draw.rect(self.image, (245, 210, 70), (21, 13, 3, 5))
        pygame.draw.rect(self.image, (245, 210, 70), (17, 13, 3, 4))
        pygame.draw.circle(self.image, (255, 245, 150), (8, 8), 2)

        self.rect = self.image.get_rect()
        self.rect.center = (
            tile_x * TILE_SIZE + TILE_SIZE // 2,
            tile_y * TILE_SIZE + TILE_SIZE // 2,
        )

    def update(self, *args, **kwargs):
        player = kwargs.get("player")
        if not player or not self.rect.colliderect(player.rect):
            return

        player.has_key = True
        self.kill()

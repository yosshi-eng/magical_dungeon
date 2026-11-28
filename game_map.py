import pygame
from settings import *

class GameMap:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        # True means wall (impassable), False means floor
        self.tiles = [[True for y in range(height)] for x in range(width)]
        self.rects = []
        
    def update_rects(self):
        """Builds a list of Pygame Rects for collision detection based on wall tiles."""
        self.rects.clear()
        for x in range(self.width):
            for y in range(self.height):
                if self.tiles[x][y]:
                    rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    self.rects.append(rect)

    def draw(self, surface, camera):
        """Draw all wall rects with camera offset."""
        for rect in self.rects:
            pygame.draw.rect(surface, COLOR_GRAY, camera.apply_rect(rect))

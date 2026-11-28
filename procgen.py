import random
from game_map import GameMap

class RectRoom:
    def __init__(self, x, y, width, height, density_factor=1.0, room_type="arena"):
        self.x1 = x
        self.y1 = y
        self.x2 = x + width
        self.y2 = y + height
        self.density_factor = density_factor # Defines how densely populated this area is
        self.room_type = room_type
        
    @property
    def center(self):
        center_x = (self.x1 + self.x2) // 2
        center_y = (self.y1 + self.y2) // 2
        return (center_x, center_y)
        
    def intersects(self, other):
        return (self.x1 <= other.x2 and self.x2 >= other.x1 and
                self.y1 <= other.y2 and self.y2 >= other.y1)

def random_odd(min_value, max_value):
    value = random.randint(min_value, max_value)
    return value if value % 2 != 0 else value + 1

def carve_room(dungeon, room):
    for ix in range(room.x1, room.x2):
        for iy in range(room.y1, room.y2):
            dungeon.tiles[ix][iy] = False

def carve_h_tunnel(dungeon, x1, x2, y, width=1):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for offset in range(-(width // 2), width // 2 + 1):
            ty = y + offset
            if 0 < x < dungeon.width - 1 and 0 < ty < dungeon.height - 1:
                dungeon.tiles[x][ty] = False

def carve_v_tunnel(dungeon, y1, y2, x, width=1):
    for y in range(min(y1, y2), max(y1, y2) + 1):
        for offset in range(-(width // 2), width // 2 + 1):
            tx = x + offset
            if 0 < tx < dungeon.width - 1 and 0 < y < dungeon.height - 1:
                dungeon.tiles[tx][y] = False

def connect_rooms(dungeon, room_a, room_b):
    x1, y1 = room_a.center
    x2, y2 = room_b.center

    if random.choice([True, False]):
        carve_h_tunnel(dungeon, x1, x2, y1)
        carve_v_tunnel(dungeon, y1, y2, x2)
    else:
        carve_v_tunnel(dungeon, y1, y2, x1)
        carve_h_tunnel(dungeon, x1, x2, y2)

def can_carve_dead_end(dungeon, path, room_exit):
    path_set = set(path)
    for index, (x, y) in enumerate(path):
        if not (1 <= x < dungeon.width - 1 and 1 <= y < dungeon.height - 1):
            return False
        if not dungeon.tiles[x][y]:
            return False

        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) == room_exit or (nx, ny) in path_set:
                continue
            if not dungeon.tiles[nx][ny]:
                return False

    return True

def carve_dead_end_corridor(dungeon, room):
    directions = [
        (-1, 0, room.x1 - 1, None),
        (1, 0, room.x2, None),
        (0, -1, None, room.y1 - 1),
        (0, 1, None, room.y2),
    ]
    random.shuffle(directions)

    for dx, dy, fixed_x, fixed_y in directions:
        for _ in range(8):
            length = random.randint(3, 6)

            if dx != 0:
                y = random.randint(room.y1 + 1, room.y2 - 2)
                start_x = fixed_x
                room_exit = (room.x1, y) if dx < 0 else (room.x2 - 1, y)
                path = [(start_x + dx * step, y) for step in range(length)]
            else:
                x = random.randint(room.x1 + 1, room.x2 - 2)
                start_y = fixed_y
                room_exit = (x, room.y1) if dy < 0 else (x, room.y2 - 1)
                path = [(x, start_y + dy * step) for step in range(length)]

            if not can_carve_dead_end(dungeon, path, room_exit):
                continue

            for x, y in path:
                dungeon.tiles[x][y] = False
            return path[-1]

    return None

def place_dead_end_corridors(dungeon, rooms):
    dungeon.dead_ends = []
    for room in rooms[1:]:
        if random.random() > 0.65:
            continue

        dead_end = carve_dead_end_corridor(dungeon, room)
        if dead_end:
            dungeon.dead_ends.append(dead_end)

def rotate_shape(shape):
    return [(-y, x) for x, y in shape]

def get_random_obstacle_shape():
    shapes = [
        [(0, 0)],
        [(0, 0), (1, 0), (0, 1)],
        [(0, 0), (-1, 0), (1, 0), (0, 1)],
    ]
    shape = random.choice(shapes)
    for _ in range(random.randint(0, 3)):
        shape = rotate_shape(shape)
    return shape

def can_place_obstacle(dungeon, room, shape, origin, blocked_tiles):
    cx, cy = room.center
    for ox, oy in shape:
        x = origin[0] + ox
        y = origin[1] + oy

        if not (room.x1 + 1 <= x < room.x2 - 1 and room.y1 + 1 <= y < room.y2 - 1):
            return False
        if abs(x - cx) <= 1 and abs(y - cy) <= 1:
            return False
        if (x, y) in blocked_tiles or dungeon.tiles[x][y]:
            return False

    return True

def place_room_obstacles(dungeon, room):
    room_area = (room.x2 - room.x1) * (room.y2 - room.y1)
    obstacle_count = 1 if room_area < 40 else 2
    blocked_tiles = set()

    for _ in range(obstacle_count):
        placed = False
        for _ in range(24):
            shape = get_random_obstacle_shape()
            origin = (
                random.randint(room.x1 + 1, room.x2 - 2),
                random.randint(room.y1 + 1, room.y2 - 2),
            )

            if not can_place_obstacle(dungeon, room, shape, origin, blocked_tiles):
                continue

            for ox, oy in shape:
                x = origin[0] + ox
                y = origin[1] + oy
                dungeon.tiles[x][y] = True
                blocked_tiles.add((x, y))
            placed = True
            break

        if not placed:
            break

def intersects_with_padding(room, rooms, padding=2):
    padded = RectRoom(
        room.x1 - padding,
        room.y1 - padding,
        (room.x2 - room.x1) + padding * 2,
        (room.y2 - room.y1) + padding * 2,
    )
    return any(padded.intersects(other_room) for other_room in rooms)

def create_exit_room(dungeon, rooms, room_size=5):
    candidates = []
    edge_positions = []

    for x in range(1, dungeon.width - room_size):
        edge_positions.append((x, 1))
        edge_positions.append((x, dungeon.height - room_size - 1))
    for y in range(1, dungeon.height - room_size):
        edge_positions.append((1, y))
        edge_positions.append((dungeon.width - room_size - 1, y))

    random.shuffle(edge_positions)
    for padding in (1, 0):
        for x, y in edge_positions:
            room = RectRoom(x, y, room_size, room_size, density_factor=0.0, room_type="exit")
            if intersects_with_padding(room, rooms, padding=padding):
                continue
            candidates.append(room)
        if candidates:
            break

    if not candidates:
        return None

    exit_room = random.choice(candidates)
    anchor_room = max(
        rooms[1:] or rooms,
        key=lambda room: (room.center[0] - exit_room.center[0]) ** 2 + (room.center[1] - exit_room.center[1]) ** 2,
    )
    connect_rooms(dungeon, anchor_room, exit_room)
    carve_room(dungeon, exit_room)
    dungeon.exit_room = exit_room
    return exit_room

def generate_dungeon(max_rooms, room_min_size, room_max_size, in_map_width, in_map_height):
    map_width = in_map_width if in_map_width % 2 != 0 else in_map_width + 1
    map_height = in_map_height if in_map_height % 2 != 0 else in_map_height + 1
    
    dungeon = GameMap(map_width, map_height)
    
    # Start from solid rock, then carve the starting room, arenas, and corridors.
    for x in range(map_width):
        for y in range(map_height):
            dungeon.tiles[x][y] = True

    start_size = room_min_size if room_min_size % 2 != 0 else room_min_size + 1
    start_size = max(3, start_size)
    start_x = (map_width // 2) - (start_size // 2)
    start_y = (map_height // 2) - (start_size // 2)
    start_room = RectRoom(start_x, start_y, start_size, start_size, density_factor=0.0, room_type="start")

    rooms = [start_room]
    carve_room(dungeon, start_room)

    arena_min_size = max(5, room_max_size - 1)
    if arena_min_size % 2 == 0:
        arena_min_size += 1
    arena_max_size = min(map_width - 4, map_height - 4, arena_min_size + 2)
    if arena_max_size % 2 == 0:
        arena_max_size -= 1

    attempts = max_rooms * 24
    while len(rooms) < max_rooms and attempts > 0:
        attempts -= 1

        rw = random_odd(arena_min_size, arena_max_size)
        rh = random_odd(arena_min_size, arena_max_size)
        rx = random.randint(1, map_width - rw - 1)
        ry = random.randint(1, map_height - rh - 1)
        density_factor = 2.0 if random.random() < 0.25 else 1.0
        new_room = RectRoom(rx, ry, rw, rh, density_factor=density_factor)

        if intersects_with_padding(new_room, rooms, padding=1):
            continue

        connect_rooms(dungeon, rooms[-1], new_room)
        carve_room(dungeon, new_room)
        rooms.append(new_room)

    if len(rooms) > 1 and not any(room.density_factor >= 2.0 for room in rooms[1:]):
        largest_room = max(rooms[1:], key=lambda room: (room.x2 - room.x1) * (room.y2 - room.y1))
        largest_room.density_factor = 2.0

    place_dead_end_corridors(dungeon, rooms)
    for room in rooms[1:]:
        place_room_obstacles(dungeon, room)

    exit_room = create_exit_room(dungeon, rooms)
    if exit_room:
        rooms.append(exit_room)
        
    dungeon.update_rects()
    return dungeon, rooms

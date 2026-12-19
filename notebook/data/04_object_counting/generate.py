"""Recreate the 64-pixel counting scenes from the benchmark seeds."""
import numpy as np

SIZE = 64
SEEDS = (42, 43, 44)
LEFT = [(y, x) for y in (4, 11, 18, 25) for x in (4, 11)]
TOKENS = (
    ("red", True),
    ("red", False),
    ("blue", True),
    ("blue", False),
    ("green", True),
    ("green", False),
)
PALETTES = (
    {"red": (232, 60, 53), "blue": (52, 121, 218), "green": (46, 201, 111)},
    {"red": (223, 99, 118), "blue": (87, 107, 195), "green": (93, 171, 120)},
)


def paint(background, scene, shifted):
    image = background.copy()
    for (y, x), (kind, radius) in scene:
        color, circle = TOKENS[kind]
        dy, dx = np.ogrid[-radius : radius + 1, -radius : radius + 1]
        mask = (
            dy**2 + dx**2 <= radius**2
            if circle
            else np.ones((2 * radius + 1,) * 2, bool)
        )
        image[y - radius : y + radius + 1, x - radius : x + radius + 1][mask] = (
            PALETTES[shifted][color]
        )
    return image


def background_image(rng, shifted):
    if not shifted:
        low = int(rng.integers(18, 43))
        return rng.integers(low, low + 9, size=(SIZE, SIZE, 3), dtype=np.uint8)
    row, col = np.indices((SIZE, SIZE))
    phase = int(rng.integers(0, 8))
    pattern = 45 + 32 * (((row + col + phase) // 4) % 2)
    return (pattern[:, :, None] + rng.integers(0, 12, size=(SIZE, SIZE, 3))).astype(
        np.uint8
    )


def scenes(total, red, seed, n, paired=False, stripes=False):
    # Tile the original 4 x 4 layout on a larger canvas. Every half has 32 slots.
    cells = [(y+t, x+s) for t in (0,32) for s in (0,16) for y,x in LEFT]
    rng = np.random.default_rng(seed)
    counts = np.arange(n) % (red-1 if paired else red)
    rng.shuffle(counts)
    images, labels = [], []
    for count in counts:
        # Draw ALL positions and distractors even if we will use only a prefix.
        # This keeps the background, red circles and swap unchanged as density rises.
        dy, dx = rng.integers(-1,2,size=2)
        halves = []
        for offset, how_many in [(0,count),(32,red-count)]:
            half = []
            for j,idx in enumerate(rng.permutation(len(cells))):
                y,x = cells[idx]
                kind, radius = int(rng.integers(1,6)), int(rng.integers(1,3))
                half.append(((y+dy,x+dx+offset),(0 if j < how_many else kind,radius)))
            halves.append(half[:total//2])
        left,right = halves
        bg = background_image(rng,stripes)
        images.append(paint(bg,left+right,stripes))
        labels.append(count)
        if paired:
            # Swap a non-target on the left with a red circle on the right.
            p,a = left[count]
            q,b = right[0]
            left[count],right[0] = (p,b),(q,a)
            images.append(paint(bg,left+right,stripes))
            labels.append(count+1)
    return np.array(images), np.array(labels)


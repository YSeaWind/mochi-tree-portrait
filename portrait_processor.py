"""Local photo inference and rendering for MochiTree ornaments."""

import base64
from functools import lru_cache
import hashlib
import io
from pathlib import Path
import tempfile
from urllib.request import urlopen
import warnings

import cv2
import mediapipe as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, UnidentifiedImageError

WIDTH, HEIGHT = 450, 460
MAX_BYTES = 24 * 1024 * 1024
HAIR, SKIN, FACE, CLOTHES, ACCESSORY = 1, 2, 3, 4, 5
MODEL_URL = (
    'https://storage.googleapis.com/mediapipe-models/image_segmenter/'
    'selfie_multiclass_256x256/float32/1/selfie_multiclass_256x256.tflite'
)
MODEL_HASH = 'c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0'
MODEL_SIZE = 16_371_837


class PortraitError(ValueError):
    pass


def model_path():
    cache = Path.home() / '.cache' / 'mochi-tree'
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / 'selfie_multiclass_v1.tflite'
    if path.is_file() and path.stat().st_size == MODEL_SIZE:
        if hashlib.sha256(path.read_bytes()).hexdigest() == MODEL_HASH:
            return path
    with urlopen(MODEL_URL, timeout=35) as response:
        data = response.read(MODEL_SIZE + 1)
    if len(data) != MODEL_SIZE or hashlib.sha256(data).hexdigest() != MODEL_HASH:
        raise PortraitError('model')
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as temp:
        temp.write(data)
        replacement = Path(temp.name)
    try:
        replacement.replace(path)
    finally:
        replacement.unlink(missing_ok=True)
    return path


@lru_cache(maxsize=1)
def segmenter():
    options = mp.tasks.vision.ImageSegmenterOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path())),
        output_category_mask=True,
        output_confidence_masks=False,
    )
    return mp.tasks.vision.ImageSegmenter.create_from_options(options)


def decode_photo(data):
    if not data or len(data) > MAX_BYTES:
        raise PortraitError('size')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=['JPEG', 'PNG', 'WEBP', 'AVIF']) as photo:
                if photo.width * photo.height > 48_000_000:
                    raise PortraitError('size')
                photo = ImageOps.exif_transpose(photo).convert('RGB')
                photo.thumbnail((960, 960), Image.Resampling.LANCZOS)
                return photo
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise PortraitError('size') from error
    except (UnidentifiedImageError, OSError, KeyError) as error:
        raise PortraitError('format') from error


def largest_face(labels):
    _, _, stats, _ = cv2.connectedComponentsWithStats((labels == FACE).astype(np.uint8), connectivity=8)
    if len(stats) == 1:
        raise PortraitError('face')
    x, y, width, height, _ = max(stats[1:], key=lambda row: row[cv2.CC_STAT_AREA])
    if width < labels.shape[1] * 0.022 or height < labels.shape[0] * 0.027:
        raise PortraitError('face')
    return int(x), int(y), int(width), int(height)


def cut_head(photo, labels, face):
    x, y, w, h = face
    cx = x + w / 2
    base = y + h
    grid_y, grid_x = np.ogrid[:photo.height, :photo.width]
    distance_x = abs(grid_x - cx)
    _, strands = cv2.connectedComponents((labels == HAIR).astype(np.uint8), connectivity=8)
    roots = (labels == HAIR) & (distance_x < w * 1.16) & (grid_y > y - h * 0.85) & (grid_y < base + h * 0.24)
    hair = np.isin(strands, np.unique(strands[roots]))
    near_face = (grid_y > y - h * 0.23) & (grid_y < base + h * 0.07)
    skin = (labels == FACE) & (distance_x < w * 0.65) & near_face
    accessories = (labels == ACCESSORY) & near_face & (distance_x < w * 0.58) & (grid_y < base)
    mask = Image.fromarray(((hair | skin | accessories) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.65))
    rgba = photo.copy()
    rgba.putalpha(mask)
    left, top, right, bottom = mask.getbbox()
    above_chin = base - top
    scale = min(278 / (right - left), 184 / above_chin, 195 / w)
    upper_height = max(1, round(above_chin * scale))
    upper_width = max(1, round((right - left) * scale))
    placed_x = round(WIDTH / 2 + (left - cx) * scale)
    lower_height = min(86, round((bottom - base) * scale))
    head = Image.new('RGBA', (WIDTH, HEIGHT))
    head.alpha_composite(rgba.crop((left, top, right, base)).resize((upper_width, upper_height), Image.Resampling.LANCZOS),
                         (placed_x, 204 - upper_height))
    if lower_height > 0:
        head.alpha_composite(rgba.crop((left, base, right, bottom)).resize((upper_width, lower_height), Image.Resampling.LANCZOS),
                             (placed_x, 204))
    return head, (204 + lower_height) / HEIGHT


def quantized_colors(pixels):
    if len(pixels) < 25:
        return []
    pixels = pixels[::max(1, len(pixels) // 14_000)]
    source = Image.fromarray(pixels.reshape(1, -1, 3))
    reduced = source.quantize(colors=8)
    palette = reduced.getpalette()
    return [(count / len(pixels), tuple(palette[index * 3:index * 3 + 3]))
            for count, index in sorted(reduced.getcolors(), reverse=True)]


def mix(color, target, weight):
    return tuple(round(a * (1 - weight) + b * weight) for a, b in zip(color, target))


def color_distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def outfit_colors(pixels, labels, face):
    x, y, w, h = face
    grid_y, grid_x = np.ogrid[:labels.shape[0], :labels.shape[1]]
    distance_x = abs(grid_x - (x + w / 2))
    below = (grid_y - y - h) / h
    fabric = labels == CLOTHES
    upper = fabric & (below > 0.07) & (below < 2.75) & (distance_x < w * 2)
    chest = upper & (distance_x < w * 0.92)
    palette = quantized_colors(pixels[chest]) or quantized_colors(pixels[upper])
    primary = palette[0][1] if palette else (90, 113, 128)
    sleeves = quantized_colors(pixels[upper & (distance_x > w * 0.92)])
    sleeve = sleeves[0][1] if sleeves else primary
    if color_distance(primary, sleeve) < 37:
        sleeve = mix(primary, (16, 20, 30), 0.16)

    # Keep a contrasting visible fabric color when possible. Subtle folds become shading.
    candidates = [(weight * min(115, color_distance(primary, color)), color) for weight, color in palette[1:]
                  if weight >= 0.045 and color_distance(primary, color) >= 54]
    accent = max(candidates)[1] if candidates else mix(primary, (242, 237, 218), 0.24)
    lower = quantized_colors(pixels[fabric & (below > 3.25) & (below < 5.55) & (distance_x < w * 1.15)])
    trousers = lower[0][1] if lower else mix(primary, (23, 28, 40), 0.67)
    face_pixels = pixels[y:y + h, x:x + w][labels[y:y + h, x:x + w] == FACE]
    skin = tuple(int(channel) for channel in np.median(face_pixels, axis=0))
    return dict(primary=primary, sleeves=sleeve, accent=accent, trousers=trousers, skin=skin), bool(palette)


def body_template(colors):
    scale = 2
    size = (WIDTH * scale, HEIGHT * scale)
    body = Image.new('RGBA', size)
    ink = (23, 22, 33)
    parchment = (232, 218, 194)
    fur = (241, 228, 206)
    gold = (216, 159, 75)
    shirt, sleeves, accent, trousers = (colors[key] for key in ('primary', 'sleeves', 'accent', 'trousers'))
    festive = (144, 35, 53) if shirt[0] <= shirt[1] + 30 else (20, 87, 72)
    scarf = mix(festive, accent, 0.24)
    rng = np.random.default_rng(6083)

    def pixels(vertices):
        return [(round(x * scale), round(y * scale)) for x, y in vertices]

    def outline(vertices):
        mask = Image.new('L', size)
        ImageDraw.Draw(mask).polygon(pixels(vertices), fill=255)
        return mask

    def rounded(bounds, radius):
        mask = Image.new('L', size)
        ImageDraw.Draw(mask).rounded_rectangle(tuple(v * scale for v in bounds), radius * scale, fill=255)
        return mask

    def line(vertices, fill, width=1):
        ImageDraw.Draw(body).line(pixels(vertices), fill, width=round(width * scale), joint='curve')

    def dot(x, y, radius, fill):
        box = tuple(round(v * scale) for v in (x - radius, y - radius, x + radius, y + radius))
        ImageDraw.Draw(body).ellipse(box, fill=fill)

    def paint(mask, color, *, gloss=1.0, grain=1.5, quilt=False, rim=1.5):
        box = mask.getbbox()
        if rim:
            edges = mask.filter(ImageFilter.MaxFilter(2 * round(rim * scale) + 1))
            shadow = Image.new('RGBA', size, (*ink, 255))
            shadow.putalpha(edges)
            body.alpha_composite(shadow)
        x1, y1, x2, y2 = box
        h, w = y2 - y1, x2 - x1
        y, x = np.ogrid[:h, :w]
        nx, ny = x / max(1, w - 1), y / max(1, h - 1)
        key_light = np.exp(-((nx - 0.32) ** 2 / 0.14 + (ny - 0.28) ** 2 / 0.19))
        bounce = np.exp(-((nx - 0.92) ** 2 / 0.025 + (ny - 0.76) ** 2 / 0.20))
        shadow = (nx - 0.48) ** 2 * 86 + ny * 16
        intensity = (39 * key_light + 19 * bounce - shadow) * gloss
        if quilt:
            phase = ((y / scale + y1 / scale) + (nx - 0.5) ** 2 * 12) % 24
            intensity += 8 * np.sin(phase * np.pi / 24) - 12 * np.exp(-((phase - 22) / 2.0) ** 2)
        intensity += rng.normal(0, grain, (h, w))
        base = np.asarray(color, dtype=float)
        texture = np.clip(base + intensity[..., None] * (1, 0.91, 0.86), 0, 255).astype(np.uint8)
        layer = Image.fromarray(texture).convert('RGBA')
        layer.putalpha(mask.crop(box))
        body.alpha_composite(layer, (x1, y1))

    # Tapered snow pants and stitched insulated boots.
    for left in (179, 226):
        paint(rounded((left, 341, left + 45, 430), 14), trousers, quilt=True)
        paint(rounded((left - 5, 394, left + 49, 447), 15), mix(trousers, ink, 0.56), gloss=1.22)
        paint(rounded((left - 4, 425, left + 50, 445), 9), mix(trousers, ink, 0.38), gloss=1.45, rim=0)
        paint(rounded((left - 4, 438, left + 50, 448), 5), mix(ink, parchment, 0.20), gloss=0.65, rim=0)
        for x in (left + 3, left + 13, left + 23, left + 33, left + 43):
            line([(x, 443), (x, 446)], ink, 1.4)
        for y in (409, 415, 421):
            line([(left + 14, y), (left + 29, y - 1)], mix(fur, gold, 0.29), 1.7)

    # Rounded mitten thumbs sit in front of the padded sleeves.
    for left, thumb in ((121, 143), (294, 290)):
        paint(rounded((thumb, 336, thumb + 16, 361), 8), scarf, grain=3)
        paint(rounded((left, 334, left + 35, 373), 15), scarf, gloss=1.22, grain=3)
    left_sleeve = [(204, 220), (180, 220), (164, 230), (150, 244), (140, 260), (129, 294),
                   (116, 329), (118, 339), (126, 345), (153, 350), (164, 343), (172, 317),
                   (187, 283), (208, 260)]
    paint(outline(left_sleeve), sleeves, quilt=True)
    paint(outline([(450 - x, y) for x, y in left_sleeve]), sleeves, quilt=True)
    for left in (118, 293):
        paint(rounded((left, 328, left + 39, 349), 9), fur, gloss=0.85, grain=6)
        line([(left + 4, 333), (left + 35, 333)], (255, 241, 218), 1)

    # A soft hem and shaped quilted jacket are shaded separately from the sleeves.
    paint(rounded((163, 345, 287, 375), 15), fur, gloss=0.8, grain=6)
    coat = [(199, 214), (185, 216), (173, 224), (166, 238), (163, 262), (165, 291),
            (157, 328), (158, 346), (165, 356), (183, 360), (267, 360), (285, 356),
            (292, 346), (293, 328), (285, 291), (287, 262), (284, 238), (277, 224),
            (265, 216), (251, 214), (225, 230)]
    paint(outline(coat), shirt, gloss=1.35, quilt=True)
    for side in (-1, 1):
        near = 225 + side * 32
        far = 225 + side * 50
        line([(near, 317), (far, 329)], mix(shirt, ink, 0.53), 4)
        line([(near, 316), (far, 327)], mix(shirt, parchment, 0.35), 1.5)
        line([(225 + side * 54, 254), (225 + side * 56, 282)], mix(shirt, parchment, 0.21), 1.3)
    line([(222, 231), (222, 354)], mix(shirt, ink, 0.52), 5)
    line([(224, 232), (224, 354)], mix(shirt, parchment, 0.48), 1.6)
    for y in range(246, 349, 5):
        line([(224, y), (227, y)], mix(gold, parchment, 0.39), 1)

    # Fur collar and offset knitted scarf leave the photo's face and hair clear.
    paint(rounded((206, 191, 244, 221), 12), colors['skin'], gloss=0.62, rim=0)
    paint(rounded((186, 208, 264, 240), 13), fur, gloss=0.9, grain=6)
    paint(outline([(235, 222), (255, 225), (250, 261), (256, 296), (249, 305), (223, 308),
                   (218, 300), (224, 269), (227, 238)]), scarf, gloss=1.22, grain=3)
    paint(rounded((185, 219, 261, 244), 11), scarf, gloss=1.25, grain=3)
    stripe = mix(scarf, fur, 0.57)
    for x in range(194, 254, 5):
        line([(x, 225), (x - 2, 236)], mix(scarf, fur, 0.20), 1)
    for y in (277, 284, 291):
        line([(222, y + 3), (253, y)], stripe, 2)
    for x in range(224, 251, 5):
        line([(x, 301), (x - 1, 311)], mix(scarf, gold, 0.18), 1.5)

    # Small enamel star set in a brass bezel.
    dot(263, 272, 14, (*mix(shirt, ink, 0.60), 255))
    dot(263, 270, 12, (*gold, 255))
    dot(263, 270, 9.5, (*mix(scarf, ink, 0.22), 255))
    star = [(263, 262), (265, 267), (270, 270), (265, 272), (263, 278),
            (261, 272), (256, 270), (261, 268)]
    ImageDraw.Draw(body).polygon(pixels(star), fill=(*parchment, 255))
    dot(258, 263, 1.4, (255, 244, 211, 255))
    return body.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)

def prepare_portrait(data):
    photo = decode_photo(data)
    pixels = np.asarray(photo)
    input_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=pixels)
    mask = segmenter().segment(input_image).category_mask
    if mask is None:
        raise PortraitError('face')
    labels = mask.numpy_view().squeeze()
    if labels.shape != (photo.height, photo.width):
        labels = cv2.resize(labels, photo.size, interpolation=cv2.INTER_NEAREST)
    face = largest_face(labels)
    head, head_fraction = cut_head(photo, labels, face)
    colors, has_outfit = outfit_colors(pixels, labels, face)
    ornament = body_template(colors)
    ornament.alpha_composite(head)
    png = io.BytesIO()
    ornament.save(png, format='PNG')
    return {
        'version': 1,
        'headFraction': round(head_fraction, 4),
        'hasOutfit': has_outfit,
        'palette': {role: '#%02x%02x%02x' % color for role, color in colors.items() if role != 'skin'},
        'image': base64.b64encode(png.getvalue()).decode('ascii'),
    }

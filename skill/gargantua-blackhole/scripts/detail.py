"""Directional finishing pass for the rolled, 300 mm Cycles shot.

All distances are in 640-wide optical coordinates, even at delivery resolution.
The texture source is a moving Cycles plate, not a still or a tutorial frame.
"""
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Look:
    strands: float = 1.0
    smoke: float = 1.0
    glint: float = 1.0
    shadows: float = 1.0
    haze: float = 1.0
    velocity: float = 1.0


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def gaussian(x, sigma):
    return np.exp(-0.5 * (x / sigma) ** 2)


def profile(x, pairs):
    positions, values = zip(*pairs)
    return np.interp(x, positions, values).astype('f')


def blur(a, sigma):
    return cv2.GaussianBlur(a, (0, 0), sigma)


# Cross sections in display light. Preserve the absorption troughs between
# the hot, broad inner lane and the much finer copper lanes outside it.
UPPER = ((116, 0), (121, 10), (125, 46), (129, 86), (133, 135), (135, 128),
         (139, 156), (143, 183), (146, 206), (149, 215), (152, 201),
         (157, 212), (160, 218), (165, 207), (168, 188), (172, 144),
         (176, 131), (179, 150), (181, 169), (183, 149), (186, 100), (188, 111),
         (191, 51), (195, 56), (198, 113), (199, 100), (201, 144), (204, 119),
         (205, 82), (208, 115), (210, 52), (212, 84), (214, 52), (218, 21), (222, 0))
LOWER = ((114, 0), (118, 18), (121, 53), (124, 116), (128, 145), (130, 148),
         (133, 190), (137, 218), (139, 191), (141, 209), (143, 191),
         (145, 210), (150, 210), (153, 181), (157, 108), (163, 135),
         (167, 91), (170, 61), (172, 76), (175, 131), (177, 124),
         (180, 106), (182, 83), (186, 42), (191, 4), (197, 0))
NEAR = ((-16, 0), (-5, 6), (0, 30), (4, 80), (7, 178), (10, 225),
        (14, 249), (17, 243), (19, 214), (22, 205), (25, 178), (29, 157),
        (32, 159), (36, 107), (39, 83), (43, 58), (49, 22), (54, 0))


def colors():
    # The film shoulder loses saturation only at the *very* hottest values.
    palette = np.array([[0, 0, 0, 0], [20, 31, 20, 17], [55, 69, 45, 35],
                        [90, 110, 80, 67], [135, 160, 125, 103], [170, 195, 161, 135],
                        [200, 222, 197, 172], [220, 240, 218, 193], [235, 247, 234, 211],
                        [248, 252, 247, 229], [260, 255, 254, 246], [310, 255, 255, 254]])
    return np.stack([np.interp(np.arange(4096) / 10, palette[:, 0], c)
                     for c in palette.T[1:]], -1).astype('f')


class Shot:
    def __init__(self, width, look=Look(), overscan=False):
        self.width, self.height = (2 * width, 2 * width) if overscan else (width, width * 9 // 16)
        self.look = look
        self.scale = width / 640
        self.lut = colors()
        self.rng = np.random.default_rng(1693)
        # Use the same band-limited random field at every time. Move the
        # sampling coordinates instead of changing the seed between frames.
        tex = self.rng.normal(size=(1536, 1536)).astype('f')
        tex = blur(np.pad(tex, 10, mode='wrap'), 1.8)[10:-10, 10:-10]
        self.field = np.ascontiguousarray(tex / tex.std())
        self.C = float(np.cos(np.deg2rad(11.7)))
        self.S = float(np.sin(np.deg2rad(11.7)))
        y, x = np.indices((self.height, self.width), dtype='f')
        x = (x + 0.5) / self.scale - 462.05
        y = (y + 0.5) / self.scale - 184.0
        if overscan:
            x -= 320
            y -= 460
        self.u0 = x * self.C - y * self.S
        self.v0 = y * self.C + x * self.S
        self.sky = self.atmosphere(x, y)
        # Stable sub-code-value dither keeps the low blue gradients smooth.
        self.dither = self.rng.uniform(-0.8, 0.8, size=x.shape).astype('f')

    def noise(self, x, y, sx, sy, offset):
        return cv2.remap(self.field, x * (2.55 / sx) + offset, y * (2.55 / sy) + offset * 2,
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

    def atmosphere(self, x, y):
        haze = (0.73 * gaussian(x + 57, 165) * gaussian(y + 18, 167)
                + 0.87 * gaussian(x + 208, 110) * gaussian(y - 58, 111)
                + 0.64 * gaussian(x - 160, 140) * gaussian(y + 8, 163))
        haze += 0.115 * gaussian(x + 232, 164) * gaussian(y - 58, 126)
        haze += 0.016 * self.noise(x, y, 57, 39, 214)
        haze *= self.look.haze
        dust = np.zeros_like(x)
        for _ in range(285):
            center = (self.rng.integers(self.width), self.rng.integers(self.height))
            dust[center[1], center[0]] = 10 + 82 * self.rng.random()**4
        dust = blur(dust, max(0.4, self.scale * 0.28)) * self.scale ** 1.45
        dust *= smooth(160, 330, np.hypot(x, y))
        return np.maximum(0, haze[..., None] * np.array([22, 44, 61], 'f') + dust[..., None])

    def set_plate(self, image, t):
        # Cancel the plate's baked push-in before mapping its structure into
        # the revised shot. Separate density from detail lost under Filmic.
        self.plate_scale = (106.56 / 114.02) * 12.55 / (12.55 - 0.35 * t)
        y = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        y = y.astype('f')
        self.plate = np.stack((y, y - blur(y, 4 * image.shape[1] / 640)), -1)

    def sample(self, u, v):
        res = self.plate.shape[1] / 640
        x = (465.92 + (self.C * u + self.S * v) * self.plate_scale) * res - 0.5
        y = (174.88 + (self.C * v - self.S * u) * self.plate_scale) * res - 0.5
        val = cv2.remap(self.plate, x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        return val[:, :, 0], val[:, :, 1]

    def streams(self, distance, radius, t):
        n = self.noise
        x = distance + t * (156 - 0.46 * radius)
        bend = (n(x, radius, 47, 13, 153) * 1.29 + n(x, radius, 10, 4, 243) * 0.18)
        q = radius + bend
        silk = (9.1 * n(x, q, 49, 2.3, 320) + 8.6 * n(x, q, 28, 0.79, 529)
                + 8.2 * n(x, q, 16, 0.42, 730) + 6.6 * n(x, q, 6, 0.22, 471))
        return q, silk * self.look.strands

    def wisps(self, u, h, t):
        # Curved, advected sheets of turbulence on the two shoulders. Bend
        # the coordinates a second time to break up the plume silhouettes.
        n = self.noise
        x = u + 58 * t
        y = h - 59 * np.exp((175 - np.abs(u)) / 64)
        y += 4.2 * n(x, y, 22, 16, 724) + 1.7 * n(x, y, 9, 7.5, 629)
        x += 2.4 * n(x, y, 22, 11, 741)
        y += 1.2 * n(x, y, 9, 4, 33) + 0.55 * n(x, y, 3, 2, 321)
        y += 0.54 * n(x, y, 1.9, 1.3, 275)
        return (0.53 * n(x, y, 17, 3.4, 71) + 0.46 * n(x, y, 8, 1.95, 965)
                + 0.38 * n(x, y, 4, 1.2, 461) + 0.34 * n(x, y, 2, 0.71, 932)
                + 0.23 * n(x, y, 1, 0.45, 472) + 0.17 * n(x, y, 0.68, 0.26, 646))

    def far_side(self, u, v, r, t, fog):
        h = np.maximum(-v, -12)
        s = np.abs(u)
        # The high arc flares outward into the disk at grazing incidence.
        q = 128 + (r - 128 - 13 * np.exp(-h / 19)) / (1 + 4.1 * np.exp(-h / 24))
        along = 0.65 * u + 63 * np.arctan2(u, -v)
        q, silk = self.streams(along, q, t)
        q -= (0.022 + 0.046 * smooth(15, 140, u)) * np.maximum(0, q - 144)
        density, detail = self.sample(u, v)
        arm = smooth(95, 217, s) * (1 - smooth(30, 145, h))
        q += arm * fog * 5.5
        power = profile(q, UPPER)
        variation = silk + 0.4 * detail + 0.085 * (density - 185) - 10 * smooth(150, 209, power)
        power += smooth(0, 85, power) * variation
        power += arm * (22 + 44 * fog) * smooth(224, 186, q)
        junction = smooth(119, 175, s) * smooth(323, 182, s) * smooth(62, 4, h)
        power += junction * (0.86 * np.maximum(256 - power, 0) + 16 * fog)
        power -= 42 * gaussian(s - 131, 10) * gaussian(h - 7, 13)

        # Beyond the hot shoulder the backlight separates from the main
        # band. A ragged plume stays visible above a dark, translucent lane.
        w = smooth(245, 364, s)
        crest = 8 + 19 * smooth(464, 252, s)
        air = (1 - 0.72 * smooth(299, 510, s)) * (83 + fog * 66)
        curl = self.noise(u + t * 58, v, 22, 13, 174)
        filament = gaussian(v + crest + 1.7 * curl, 3.4 + 3.5 * (1 - w))
        column = gaussian(v + 7, 13) * (1.92 - 1.28 * w)
        air *= 0.85 + 0.15 * self.noise(u + t * 58, v, 5.5, 1.3, 361)
        plume = air * (column + 0.90 * filament)
        power = power * (1 - w) + plume * w
        return np.maximum(power, 0) * smooth(17, -1, v)

    def underside(self, u, v, r, t):
        # The lower image is narrower, especially just behind the near side.
        k = 1 - smooth(19, 103, v)
        outer = np.clip(1.11 - 1.24 * np.exp(-v / 70), 0.15, 1)
        inner = 1 - 0.42 * k
        q = 140 + (r - 140) / (inner + (outer - inner) * smooth(137, 157, r))
        q += -1.6 * np.sin(u / 59) + k * self.noise(u + t * 35, v, 6, 3.6, 216)
        q, silk = self.streams(145 * np.arctan2(u, v), q, t)
        density, detail = self.sample(u, v)
        power = profile(q, LOWER)
        power += smooth(6, 95, power) * (silk * (0.76 + k) + detail * 0.4 + (density - 180) * 0.08)
        power -= 8 * smooth(137, 200, power)
        power *= 1 - 0.44 * k * smooth(144, 166, q)
        # These are foreground absorption lanes, not dark lines painted on
        # the lens. Phase follows the near-side flow and retains its tilt.
        n = self.noise
        x = u - t * 62
        y = v + 1.12 * n(x, v, 17, 5, 125) + 0.51 * n(x, v, 7, 3, 330)
        y += u * 0.006 + 0.002 * (r - 146)**2 - 1.5
        shadow = (0.26 * gaussian(y - 35.7, 2.3) + 0.41 * gaussian(y - 42.8, 2.2)
                  + 0.32 * gaussian(y - 50.4, 1.5) + 0.54 * gaussian(y - 57.5, 2.2)
                  + 0.39 * gaussian(y - 68.3, 1.8) + 0.15 * gaussian(y - 80, 1.9))
        shadow += k * (0.12 + 0.16 * n(x, y, 20, 0.85, 45) + 0.1 * n(x, y, 5, 1.8, 159))
        return np.maximum(0, power * (1 - shadow * self.look.shadows)) * smooth(22, 39, v)

    def foreground(self, u, v, t, fog):
        s = np.abs(u)
        n = self.noise
        x = u - 91 * t
        q = v + smooth(16, 205, s) * 4.4 - 0.6
        edge = smooth(90, 310, s)
        warp = ((1.0 + 1.1 * edge) * n(x, q, 33, 7, 112) + 0.71 * n(x, q, 14, 3.7, 407)
                + 0.36 * n(x, q, 9, 1.8, 805) + 0.14 * n(x, q, 3, 0.7, 355))
        q += warp * 0.59
        density, detail = self.sample(u, (q - 4) * 1.61)
        lane = (11 * n(x, q, 35, 2.5, 229) + 7.2 * n(x, q, 18, 1, 58)
                + 4.8 * n(x, q, 10, 0.52, 955) + 3.6 * n(x, q, 6, 0.31, 321))
        source = 0.78 * detail + 0.19 * (density - 182)
        turb = 1.28 * lane * self.look.strands + source
        power = profile(q, NEAR)
        power += (0.36 + smooth(16, 29, q) * 0.77 + edge * 0.29) * turb * smooth(5, 92, power)
        power -= 18 * smooth(15, 20, q) * smooth(35, 30, q)
        power += 11 * n(x, q, 4.5, 1.3, 69) * smooth(9, 16, q) * smooth(43, 32, q)
        tail = smooth(175, 359, s)
        power += tail * (58 * fog * smooth(36, 10, v) + self.look.smoke * n(x, q, 13, 1.8, 608) * 17)
        power *= 1 - 0.78 * smooth(225, 509, s)
        power *= 1 - 0.37 * tail * smooth(12, 27, v)
        power *= 1 - 0.48 * smooth(293, 447, s) * gaussian(q - 4, 5)
        return np.maximum(0, power) * smooth(-8, 4, q) * (1 - smooth(38, 55, q))

    def photon_ring(self, u, v, r):
        d = r - 114.02
        above = 1 - smooth(0, 6, v)
        visible = above + smooth(69, 99, v) * 0.55
        core = gaussian(d, 0.35) * visible * (1 + 0.11 * np.sin(0.046 * u))
        glint = self.look.glint * gaussian(v + 2, 9.5)
        halo = visible * (gaussian(d, 2.1) * 19 + gaussian(d, 5.5) * 14)
        halo += glint * (gaussian(d, 0.85) * 100 + gaussian(d, 3.6) * 78 + gaussian(d, 8) * 83)
        point = gaussian(d, 1.85) * gaussian(v + 69, 5.2) * smooth(0, -100, u)
        return (core[..., None] * np.array([175, 158, 147], 'f')
                + halo[..., None] * np.array([1.0, 0.74, 0.57], 'f')
                + point[..., None] * np.array([76, 19, 9], 'f'))

    def render(self, image, index, count=120, focus=None):
        t = index / (count - 1)
        self.set_plate(image, t)
        if focus is None:
            focus = 1 + 0.018 * t
        u, v = self.u0 / focus, self.v0 / focus
        r = np.hypot(u, v)
        phase = t * self.look.velocity
        fog = self.wisps(u, -v, phase) * self.look.smoke
        far = self.far_side(u, v, r, phase, fog) + self.underside(u, v, r, phase)
        near = self.foreground(u, v, phase, fog)
        # Compress highlights where the two optical paths overlap. Keep
        # far-side emission in the gaps between foreground filaments.
        power = np.power(np.maximum(0, near**4 + far**4), 0.25)
        knee = np.maximum(power - 212, 0)
        power += 38 * np.tanh(knee / 43) - knee
        disk = self.lut[np.clip(power * 10, 0, 4095).astype(np.int32)]
        disk = blur(disk, 0.34 * self.scale)
        disk[:, :, 2] *= 0.977 + 0.033 * smooth(175, 246, power)
        small = cv2.resize(disk, (640, 360), interpolation=cv2.INTER_AREA)
        bloom = 0.156 * blur(small, 4) + 0.139 * blur(small, 12)
        bloom = cv2.resize(bloom, (self.width, self.height), interpolation=cv2.INTER_LINEAR)
        ring = self.photon_ring(u, v, r)
        rgb = np.sqrt(disk**2 + self.sky**2 + bloom**2 + ring**2)
        return np.clip(rgb + 0.5 + self.dither[..., None], 0, 255).astype('uint8')
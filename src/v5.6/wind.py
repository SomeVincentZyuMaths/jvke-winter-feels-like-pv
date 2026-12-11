"""Branch motion and continuous wind across the 1920×1080 painting."""

import math

from typography import smooth


# (sung onset, release, signed strength). A swell arrives at different
# depths a fraction of a second apart and leaves a short recoil in the wood.
GUSTS = (
    (21.648, 24.527, .42), (29.983, 33.960, -.58),
    (88.371, 91.667, .86), (96.790, 100.467, .69),
    (140.547, 144.143, -.91), (148.934, 152.158, -1.06),
    (165.662, 169.068, -1.78),
)


def branch_gust(t, depth):
    delay = max(0., 1.18 - depth) * .42
    for onset, end, strength in GUSTS:
        age = t - onset - delay
        after = t - end - delay
        if -.23 < age and after < 1.65:
            swell = smooth((age+.23)/.88) * (1.-smooth(after/1.15))
            recoil = .20*math.sin(max(0.,after)*4.1)*(1.-smooth(after/1.65))
            return strength * (swell - recoil)
    return 0.


def integrated_ramp(t, width):
    if t <= 0.:
        return 0.
    if t >= width:
        return t - width*.5
    u = t/width
    return width*(u**3 - .5*u**4)


def ambient_wind(t):
    quiet = smooth((t - 176.) / 13.)
    clock = t - .28 * integrated_ramp(t - 176., 13.)
    # Integrated horizontal displacement in painting pixels. A change of shot
    # or a picked note cannot reset a flake's position or brightness.
    drift = 5.6 * clock + 18. * math.sin(.21 * clock)
    drift += 13. * (math.sin(.092 * clock + .6) - math.sin(.6))
    for onset, end, strength in GUSTS:
        drift += 2.8 * strength * (integrated_ramp(t - onset, .8)
                                   - integrated_ramp(t - end, 1.05))
    return clock, drift, 1. - .22 * quiet

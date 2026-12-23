"""What the sky tools copy from the game, and the board of a sign. No window here, so it can be tested alone."""
from __future__ import annotations

from . import modelmake

# kind: (models, which of maps.EXTRA3 has to be what, a map of the game that has it)
AIR = {"snow": ((3746,), {1: (4, 2)}, 1), "sparkles": ((16778171, 16778172), {1: (19,)}, 1), "bubbles": ((3367,), {1: (6, 18, 9, 4)}, 124),
       "falling leaves": ((16778238,), {1: (2,)}, 243), "fireflies": ((5960,), {1: (6,)}, 212), "mist": ((16782062,), {}, 2711)}
SPOT = {"fire": ((16777707,), {2: (3,)}, 53), "blue fire": ((16777707,), {2: (4,)}, 20), "smoke": ((16779023,), {6: (1,)}, 179),
        "glow in the air": ((16778077,), {6: (1,)}, 29), "light on the ground": ((16777343,), {6: (0,), 1: (-1,), 2: (-1,)}, 6)}
THIN = {"mist": .08}                    # the game has it as a sea of clouds under a map in the sky; over a meadow a few are enough
CAMP = ("light on the ground", "fire", "smoke")
SIGN_STILL = [-1, -1, -1, 65535, 770, 771, 0]
WAYS = ("to the front", "to the right", "to the back", "to the left")


def fits(scene, node, spec) -> bool:
    keys, want, _ = spec
    return node.kind == 3 and scene.model_key(node) in keys and all(node.extra3[i] in v for i, v in want.items())


def sign_mesh(w: float, h: float, post: float) -> modelmake.Mesh:
    """A board that stands upright and looks to +z, its lower edge `post` above 0; the picture is on both sides."""
    mesh = modelmake.Mesh()
    mesh.materials["water"] = {"color": (255, 255, 255)}
    for face, n in ((1, (0.0, 0.0, 1.0)), (-1, (0.0, 0.0, -1.0))):
        c = lambda x, y, u, v: ((-x * face, y, .012 * face), (u, v), n)       # seen from where it looks to, x runs to the left  # noqa: E731, B023
        a, b, d, e = c(-w / 2, post + h, 0.0, 0.0), c(w / 2, post + h, 1.0, 0.0), c(w / 2, post, 1.0, 1.0), c(-w / 2, post, 0.0, 1.0)
        # the corners of a face run the way all faces of the game's models do (their turn follows the direction the face
        # looks to; counted: 365,482 of 365,867). The back is mirrored in x, so the same order is already the other turn.
        mesh.tris += [("water", (a, d, e)), ("water", (a, b, d))]
    return mesh


def post_mesh(w: float, post: float, thick: float = .14) -> modelmake.Mesh:
    """Two legs for a board w wide whose lower edge is `post` above 0: each two crossing strips, seen from every side."""
    mesh = modelmake.Mesh()
    mesh.materials["water"] = {"color": (110, 78, 48)}
    t = thick / 2
    for x in (-w * .4, w * .4):
        for dx, dz in ((t, 0.0), (0.0, t)):
            for side in (1, -1):                     # both sides, each with the normal of its own side
                n = (-dz / t * side, 0.0, dx / t * side)
                c = lambda sx, y, u, v: ((x + sx * dx, y, sx * dz), (u, v), n)  # noqa: E731, B023
                a, b, d, e = c(-1, post + .06, 0.0, 0.0), c(1, post + .06, 1.0, 0.0), c(1, -.1, 1.0, 1.0), c(-1, -.1, 0.0, 1.0)
                mesh.tris += [("water", (a, e, d)), ("water", (a, d, b))] if side > 0 else [("water", (a, d, e)), ("water", (a, b, d))]
    return mesh


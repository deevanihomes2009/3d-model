"""Camera route of the walkthrough, in plan feet. Each shot: caption, size, floor, seconds, eye points, look-at points.
z is height above that floor; eye points and look-at points are spread evenly over the shot and smoothed."""
import numpy as np

EYE = 5.0
SHOTS = [
    ("Entrance gate", "11'-0\" main gate", 0, 5.0, [(7.2, -13), (8, -6), (11.5, 0.5)], [(13, 20, 5), (20, 9, 4.8), (29, 2, 4)]),
    ("Drawing room", "13'-3\" × 12'-1½\"", 0, 5.0, [(20.9, -4.4), (21.2, -1), (22.2, 6.1)], [(30, 4, 3.6), (30.5, 2, 3.6), (30, -1.5, 3.4)]),
    ("Bedroom (front)", "12'-10½\" × 13'-1½\"", 0, 5.0, [(21.9, 17.2), (23.2, 16.2), (24.2, 9.2)], [(30, 11, 3.4), (31.5, 12.5, 3.6), (31, 15.4, 3.4)]),
    ("Parking", "19'-7½\" × 61'-10½\"", 0, 4.5, [(8, 14), (11, 27), (16.6, 40)], [(16, 45, 5), (20, 44, 5), (24, 43, 4.6)]),
    ("Staircase hall and lift", "12'-6\" wide", 0, 5.0, [(22.0, 43.4), (22.3, 42), (22.6, 40.6)], [(30, 43, 5), (30, 38.5, 4.8), (30.5, 33, 5)]),
    ("Bedroom (rear)", "16'-3\" × 12'-0\"", 0, 4.5, [(18.6, 54.4), (20.3, 55.4), (30.2, 54.8)], [(26, 62, 3.4), (26, 63, 3.6), (22, 62.5, 3.4)]),
    ("Stairs to the first floor", "21 risers of 6\"", 0, 6.5, "stairs", None),
    ("Lobby and dining", "19'-7½\" × 27'-0\"", 1, 5.0, [(22.6, 42.2), (18.6, 42.2), (16.6, 40.2)], [(8, 42.5, 4.4), (6.5, 40, 4), (6, 33, 3.6)]),
    ("Living area", "Seating for nine", 1, 5.0, [(16.8, 38.6), (16.2, 31), (13.2, 25.8)], [(5, 31, 3.6), (4, 32.5, 3.8), (6, 39, 4)]),
    ("Dining and pooja", "Table for eight", 1, 5.0, [(16.4, 39.2), (15.6, 46.2), (13.4, 49.6)], [(7, 45.5, 3.8), (4, 45.5, 3.8), (3.5, 45.8, 3.8)]),
    ("Kitchen", "10'-4½\" × 18'-4½\"", 1, 5.0, [(21.6, 48.3), (28, 49.6), (29.3, 55.4)], [(28, 56, 4), (28.5, 62, 4), (27.4, 64.5, 4.2)]),
    ("Bedroom (rear)", "16'-3\" × 13'-0\"", 1, 5.0, [(15.4, 53.2), (14.0, 55), (13.4, 62.4)], [(6, 59, 3.4), (6, 57, 3.6), (7, 53, 3.6)]),
    ("Children's room", "13'-0\" × 17'-0\"", 1, 5.0, [(12.4, 21), (9.2, 20), (6.6, 17.7)], [(1.4, 18.4, 3.6), (1.4, 14.6, 3.6), (1.4, 10.4, 3.7)]),
    ("Master bedroom", "13'-0\" × 17'-0\"", 1, 6.0, [(16.2, 18.2), (17.6, 15), (18.2, 3.6)], [(23, 7.5, 3.6), (25, 9.5, 3.8), (24.8, 14, 3.8)]),
    ("Master toilet", "6'-6\" × 9'-3\"", 1, 4.0, [(30, 8.9), (29.3, 7), (28.2, 5.1)], [(32.5, 4.6, 3.8), (33.4, 6.6, 4), (33.4, 8, 4.2)]),
    ("Front balcony", "7'-4½\" wide", 1, 4.5, [(15.6, 0.4), (17, -2.2), (19, -4.6)], [(26, -4, 3.6), (28, -2.4, 3.8), (28, 0.6, 4.2)])]


def smooth(points, t):
    """Even, eased movement along a rounded path through the points (t 0..1)."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = np.linspace(0, len(p) - 3, 400)
    i = np.minimum(s.astype(int), len(p) - 4)
    f = (s - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    q = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    e = t + 0.6 * (t * t * (3 - 2 * t) - t)
    return np.array([np.interp(e * L[-1], L, q[:, k]) for k in range(q.shape[1])])


# Up the flight: along the middle of the 3'-6" stair, eye 5' above the step
STAIR = [(27.2, 38.4, 5.0), (29.2, 38.1, 5.4), (31.7, 37.6, 6.0), (31.9, 34, 7.7), (31.7, 29.6, 9.5), (30, 29.1, 9.8), (26, 29.0, 11.7), (23.4, 29.4, 13.0), (22.9, 31.2, 13.6), (22.9, 34.6, 15.5), (23.2, 37.4, 15.55)]
STAIR_LOOK = [(31.5, 36, 5.4), (31.8, 31, 7.4), (30.6, 28.4, 9.4), (26, 28.6, 11), (23.2, 29, 12.6), (22.8, 33, 13.8), (22.9, 38, 14.8), (23.8, 44, 15), (24.6, 46, 15)]


def camera(shot, t):
    """Eye and look-at points in feet, heights from the ground-floor level."""
    from build_plan import STOREY
    name, size, fl, sec, eye, look = SHOTS[shot]
    if eye == "stairs":
        return smooth(STAIR, t), smooth(STAIR_LOOK, t)
    base = STOREY[0] * fl
    return smooth([(x, y, EYE + base) for x, y in eye], t), smooth([(x, y, z + base) for x, y, z in look], t)

"""Art-directed secondary motion for an adult avatar, in pelvis coordinates."""
import math

GRAVITY = 9.80665


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


class HipModel:
    """One damped oscillator per landmark and axis. SI units."""

    def __init__(self, side, *, adult, softness=1.0, damping=1.0, scale=1.0):
        if adult is not True or side not in ("L", "R"):
            raise ValueError("Specify adult=True and side L or R")
        if not (0.5 <= softness <= 2 and 0.25 <= damping <= 2 and 0.5 <= scale <= 2):
            raise ValueError("Parameter outside supported range")
        self.rest = {}
        self._springs = {}
        self._cap = 0.045 * scale
        sign = 1 if side == "L" else -1
        # Central point and two elliptical rings, mirrored on the right.
        for radius, count in [(0, 1), (0.5, 6), (1, 12)]:
            for i in range(count):
                angle = math.tau * i / count
                u, v = radius * math.cos(angle), radius * math.sin(angle)
                key = f"H{len(self.rest):02d}"
                self.rest[key] = tuple(scale*x for x in (
                    sign*(0.09+0.078*u), -0.045+0.10*v, -0.15+0.05*radius**2))
                # Stiffer perimeter, more compliant lower region.
                factor = (1 + 0.55*radius**2 + 0.14*v) / math.sqrt(softness)
                self._springs[key] = [(w*w, 0.76*damping*w)
                                      for w in (math.tau*f*factor for f in (4.4, 3.6, 4.9))]
        self.reset()

    def reset(self):
        self._state = {key: [(0., 0.)]*3 for key in self.rest}

    def step(self, dt, drive):
        """Advance by dt seconds under a constant nine-component drive."""
        if not (0 < dt <= 1 and len(drive) == 9 and all(map(math.isfinite, drive))):
            raise ValueError("Expected 0 < dt <= 1 and nine finite drive values")
        a, w, alpha = drive[:3], drive[3:6], drive[6:]
        force = a[0], a[1]+GRAVITY, a[2]
        n = math.ceil(dt*480)
        h = dt/n
        out = {}
        for key, r in self.rest.items():
            euler = cross(alpha, r)
            radial = cross(w, cross(w, r))
            state = self._state[key]
            for i, (k, c) in enumerate(self._springs[key]):
                acc = force[i]-euler[i]-radial[i]
                x, speed = state[i]
                for _ in range(n):
                    speed += h*(acc-k*x-c*speed)
                    x += h*speed
                state[i] = x, speed
            xyz = [x for x, _ in state]
            gain = self._cap / math.hypot(self._cap, *xyz)
            out[key] = tuple(x*gain for x in xyz)
        return out

    def positions(self, displacement):
        return {key: tuple(a+b for a, b in zip(p, displacement[key]))
                for key, p in self.rest.items()}

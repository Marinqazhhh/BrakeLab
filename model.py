"""Two-car longitudinal experiment. SI units. No third-party dependencies."""
from dataclasses import dataclass
from math import sqrt, inf
from typing import Optional

EPS = 1e-9

@dataclass(frozen=True)
class Case:
    kind: str = "hard"
    speed: float = 20.0   # both cars initially, except static target
    gap: float = 24.0     # ego front -> lead rear, so no length correction
    lag: float = 0.5      # command to actual braking
    brake: float = 7.0    # ego braking magnitude

def lead_action(kind, t):
    """The scripted lead never reacts to ego. t=0 is the disturbance onset."""
    if kind == "hard": return -8.0
    if kind == "soft": return -3.0
    if kind == "pulse": return -4.0 if t < 2 else (4.0 if t < 4 else 0.0)
    if kind in ("steady", "static"): return 0.0
    raise ValueError(kind)

def first_contact(g, u, a, h):
    """First zero of gap g + u*t + a*t²/2 and minimum up to that event.
    u = lead speed minus ego speed. Both endpoints can be positive even
    when there is a contact in between. Check the vertex as well.
    """
    def dist(t): return g + t*(u + 0.5*a*t)
    low = min(g, dist(h))
    if a > 0 and 0 < -u/a < h:
        low = min(low, dist(-u/a))
    if low > EPS: return None, low
    if g <= 0: return 0.0, 0.0
    if abs(a) < 1e-12:
        root = -g/u if u < 0 else 0.0
    else:
        disc = max(0.0, u*u - 2*a*g)
        # Descending crossing. Rationalise when u is negative.
        root = 2*g/(-u + sqrt(disc)) if u < 0 else (-u-sqrt(disc))/a
    return min(h, max(0.0, root)), 0.0

def simulate(c, threshold: Optional[float], sample=0.1, horizon=12.0, trace=False):
    """State is continuous between sensor ticks. threshold=None means coast.
    The controller samples TTC, latches once, waits lag, then brakes to rest.
    """
    if min(c.gap, c.speed, c.brake, sample, horizon) <= 0 or c.lag < 0:
        raise ValueError("Invalid scenario")
    if threshold is not None and threshold <= 0: raise ValueError("Invalid TTC threshold")
    if c.kind == "pulse" and c.speed < 8: raise ValueError("Pulse would reverse")
    t, x, y = 0., 0., c.gap
    v, w = c.speed, 0. if c.kind == "static" else c.speed
    trigger, onset, tick, min_gap = None, None, 0, c.gap
    history = []
    def record():
        if trace: history.append([round(z,7) for z in (t,x,y,v,w,max(0., y-x))])
    def finish(contact):
        return dict(contact=contact, t_end=t, trigger=trigger, brake_on=onset,
                    min_gap=min_gap, ego_hit=v if contact else None,
                    closing_hit=max(0.,v-w) if contact else None), history
    record()
    while t < horizon-EPS:
        # 1. Measure only on sensor ticks, even if a stop splits this tick.
        if t >= tick*sample-EPS:
            closing = v-w
            ttc = (y-x)/closing if closing > EPS else inf
            if trigger is None and threshold is not None and ttc <= threshold+EPS:
                trigger = t
            tick += 1
        # 2. Separate command and actuation. Acceleration changes split the step.
        due = trigger+c.lag if trigger is not None else inf
        if due <= t+EPS and onset is None: onset=t
        ae = -c.brake if onset is not None and v>EPS else 0.
        al = lead_action(c.kind, round(t,10))
        if w <= EPS and al < 0: al=0.
        boundaries = [horizon, tick*sample]
        if due > t+EPS: boundaries.append(due)
        if ae < 0: boundaries.append(t-v/ae)
        if al < 0: boundaries.append(t-w/al)
        if c.kind == "pulse": boundaries.extend(z for z in (2.,4.) if z>t+EPS)
        h = min(boundaries)-t
        assert h > 0
        # 3. Check contact BEFORE committing to the endpoint.
        hit, low = first_contact(y-x, w-v, al-ae, h)
        min_gap=min(min_gap, low)
        if hit is not None: h=hit
        x += h*(v+ae*h/2)
        y += h*(w+al*h/2)
        v, w = max(0.,v+ae*h), max(0.,w+al*h)
        if v<EPS: v=0.
        if w<EPS: w=0.
        t += h
        record()
        if hit is not None: return finish(True)
        if v==w==0: break
    return finish(False)


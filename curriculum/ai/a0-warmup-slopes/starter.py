"""Warm-up · Slopes and derivatives.

Plain Python only. Press ▶ Run tests to grade your work.
"""


def slope(f, x, h=1e-5):
    """Slope of f at x, measured by nudging x both ways.

    (f(x + h) - f(x - h)) / (2h)
    For f(x) = x**2 at x = 3 the answer is very close to 6.
    """
    raise NotImplementedError


def step_downhill(x, slope_at_x, lr):
    """One step of gradient descent: move against the slope.

    step_downhill(3, 6, 0.1) -> 3 - 0.1*6 = 2.4
    """
    raise NotImplementedError


def minimise(f, start, lr=0.1, steps=100):
    """Find the x where f is lowest by walking downhill.

    Begin at `start`. Repeat `steps` times: measure the slope, take a step.
    Return the final x.
    """
    raise NotImplementedError

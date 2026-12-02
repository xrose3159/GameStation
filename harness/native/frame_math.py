"""Consistent conversion from public millisecond windows to simulation frames."""
import math


def simulation_frame_ceil(milliseconds,hz):
    """Round up after removing float round-off at positive frame boundaries.

    A JSON round trip of 1000/60 gives a number whose conversion back to frames
    is slightly above 1. Snap within four floating-point ulps, not a fixed time
    tolerance. Real post-boundary offsets still round up. Positive sub-frame
    windows never collapse to zero, even if the float calculation underflows.
    """
    scaled=milliseconds*hz/1000
    nearest=round(scaled)
    if nearest>0 and abs(scaled-nearest)<=4*math.ulp(scaled):
        return nearest
    return max(1 if milliseconds>0 else 0,math.ceil(scaled))

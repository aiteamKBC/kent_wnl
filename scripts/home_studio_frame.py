"""Trim photographic padding, keeping the complete subject and contact-shadow margin."""
import numpy as np


def frame_subject(image):
    alpha = np.asarray(image.getchannel('A'))
    y, x = np.where(alpha > 128)
    if not len(x):
        raise ValueError('No intact foreground found')
    left, top, right, bottom = int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1
    margin = max(12, round(max(right - left, bottom - top) * .035))
    return image.crop((max(0, left - margin), max(0, top - margin),
                       min(image.width, right + margin), min(image.height, bottom + margin)))

#!/usr/bin/env python3
"""One-time: cut the subject out of assets/source-photo.png -> assets/mask.png (GrabCut)."""
import os
import cv2
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
img = cv2.imread(os.path.join(ROOT, "assets", "source-photo.png"))
h, w = img.shape[:2]
sm = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
H, W = sm.shape[:2]

mask = np.full((H, W), cv2.GC_PR_BGD, np.uint8)
poly = np.array([[0.04, 1.0], [0.0, 0.62], [0.1, 0.3], [0.2, 0.08], [0.45, 0.0], [0.72, 0.03],
                 [0.82, 0.18], [0.86, 0.5], [0.88, 0.62], [1.0, 0.72], [1.0, 1.0]])
cv2.fillPoly(mask, [(poly * [W, H]).astype(np.int32)], cv2.GC_PR_FGD)
for x, y, rw, rh in [(0.36, 0.2, 0.36, 0.5), (0.2, 0.3, 0.14, 0.5), (0.3, 0.75, 0.5, 0.25)]:
    cv2.rectangle(mask, (int(x * W), int(y * H)), (int((x + rw) * W), int((y + rh) * H)), cv2.GC_FGD, -1)
for x0, y0, x1, y1 in [(0.86, 0, 1.0, 0.6), (0, 0, 0.12, 0.5), (0.0, 0.45, 0.06, 0.58)]:
    cv2.rectangle(mask, (int(x0 * W), int(y0 * H)), (int(x1 * W), int(y1 * H)), cv2.GC_BGD, -1)
cv2.grabCut(sm, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
m = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.uint8) * 255
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)

# remove leftover background: picture frame above the hair, chair, furniture, bottle
lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
m[: int(0.07 * h), :][lum[: int(0.07 * h), :] > 80] = 0           # bright frame behind hair
m[int(0.28 * h): int(0.80 * h), int(0.76 * w):] = 0                 # chair and curtain, right
m[int(0.42 * h): int(0.60 * h), : int(0.14 * w)] = 0                # furniture and bottle, left
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
m = cv2.GaussianBlur(m, (0, 0), 2)
cv2.imwrite(os.path.join(ROOT, "assets", "mask.png"), m)
print("wrote assets/mask.png")

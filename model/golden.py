"""Bit-exact reference model of the tiny ViT chip (integer arithmetic)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SMAX = 4

def load(path=os.path.join(HERE, 'weights.json')):
    q = json.load(open(path))
    return {k: (np.array(v) if isinstance(v, list) else v) for k, v in q.items()}

def tokens(img):
    """16x16 0/1 image -> (16 tokens, 16 pixels); token t = (row t//4, col t%4) of 4x4 patches."""
    img = np.asarray(img, dtype=np.int64).reshape(4, 4, 4, 4)       # ty, py, tx, px
    return img.transpose(0, 2, 1, 3).reshape(16, 16)

def forward(img, q):
    p = tokens(img)
    pos = (q['R'][:, None, :] + q['C'][None, :, :]).reshape(16, -1)  # [t][j]
    h = np.maximum(p @ q['We'].T + pos, 0)                           # [t][j]
    s = np.clip((h @ q['u'] + q['su']) >> q['SS'], 0, SMAX)          # [t]
    v = np.clip((h @ q['M'].T + q['bv']) >> q['VS'], -8, 7)          # [t][i]
    w = 1 << s
    wc = 1 << q['sc']
    A = w @ v + wc * q['vc']
    W = w.sum() + wc
    logits = q['b'] * W + q['G'] @ A
    return dict(h=h, s=s, v=v, A=A, W=W, logits=logits, digit=int(np.argmax(logits)))

def encode_pass(img, cls):
    """Bytes of one pass: header (bit0 = 1, bits 4..1 = class) + 37 bytes of 7 pixels (bit0 = 0)."""
    bits = list(tokens(img).reshape(-1)) + [0, 0, 0]
    out = [1 | (cls << 1)]
    for n in range(0, 259, 7):
        b = 0
        for m in range(7):
            b |= int(bits[n + m]) << (m + 1)
        out.append(b)
    return bytes(out)

def encode_image(img):
    return b''.join(encode_pass(img, c) for c in range(10))

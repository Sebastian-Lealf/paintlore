"""Amplía una foto ×4 con Real-ESRGAN (x4plus, licencia BSD-3).
La red es la RRDBNet de BasicSR, escrita aquí para no instalar paquetes; los pesos se cargan sin ejecutar código (weights_only)."""
import sys, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image

class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        for i in range(1, 6): setattr(s, f'conv{i}', nn.Conv2d(nf + (i - 1) * gc, gc if i < 5 else nf, 3, 1, 1))
    def forward(s, x):
        hs = [x]
        for i in range(1, 5): hs.append(F.leaky_relu(getattr(s, f'conv{i}')(torch.cat(hs, 1)), .2))
        return s.conv5(torch.cat(hs, 1)) * .2 + x

class RRDB(nn.Module):
    def __init__(s):
        super().__init__(); s.rdb1, s.rdb2, s.rdb3 = RDB(), RDB(), RDB()
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * .2 + x

class RRDBNet(nn.Module):
    def __init__(s, nb=23):
        super().__init__()
        s.conv_first = nn.Conv2d(3, 64, 3, 1, 1); s.body = nn.Sequential(*[RRDB() for _ in range(nb)]); s.conv_body = nn.Conv2d(64, 64, 3, 1, 1)
        s.conv_up1 = nn.Conv2d(64, 64, 3, 1, 1); s.conv_up2 = nn.Conv2d(64, 64, 3, 1, 1); s.conv_hr = nn.Conv2d(64, 64, 3, 1, 1); s.conv_last = nn.Conv2d(64, 3, 3, 1, 1)
    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = F.leaky_relu(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest')), .2)
        f = F.leaky_relu(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')), .2)
        return s.conv_last(F.leaky_relu(s.conv_hr(f), .2))

def ampliar(img: np.ndarray, pesos: str, tile=384, borde=24) -> np.ndarray:
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    red = RRDBNet(); red.load_state_dict(torch.load(pesos, map_location='cpu', weights_only=True)['params_ema']); red = red.eval().to(dev).half() if dev == 'cuda' else red.eval()
    H, W, _ = img.shape; out = np.zeros((H * 4, W * 4, 3), np.float32)
    x = torch.from_numpy(img.transpose(2, 0, 1)[None]).float()
    with torch.no_grad():
        for y0 in range(0, H, tile):
            for x0 in range(0, W, tile):
                a, b = max(y0 - borde, 0), max(x0 - borde, 0); c, d = min(y0 + tile + borde, H), min(x0 + tile + borde, W)
                t = x[:, :, a:c, b:d].to(dev); t = t.half() if dev == 'cuda' else t
                r = red(t).float().clamp(0, 1)[0].cpu().numpy().transpose(1, 2, 0)
                ya, xa = (y0 - a) * 4, (x0 - b) * 4; h, w = (min(y0 + tile, H) - y0) * 4, (min(x0 + tile, W) - x0) * 4
                out[y0 * 4:y0 * 4 + h, x0 * 4:x0 * 4 + w] = r[ya:ya + h, xa:xa + w]
    return out

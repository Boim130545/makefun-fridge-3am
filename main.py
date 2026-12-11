import zlib
import struct
import sys
import os

def pack_chunk(type, data):
    length = len(data)
    chunk = struct.pack(">I", length) + type + data
    crc = zlib.crc32(type + data) & 0xFFFFFFFF
    return chunk + struct.pack(">I", crc)

def save_png(filename, width, height, pixels):
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    scanlines = bytearray()
    for y in range(height):
        scanlines.append(0)
        scanlines.extend(pixels[y * width * 3 : (y + 1) * width * 3])
    compressed_data = zlib.compress(scanlines)
    with open(filename, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(pack_chunk(b"IHDR", ihdr))
        f.write(pack_chunk(b"IDAT", compressed_data))
        f.write(pack_chunk(b"IEND", b""))

class Renderer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = [0] * (width * height * 3)

    def set_pixel(self, x, y, r, g, b):
        if 0 <= x < self.width and 0 <= y < self.height:
            idx = (y * self.width + x) * 3
            self.pixels[idx] = r
            self.pixels[idx+1] = g
            self.pixels[idx+2] = b

    def fill_rect(self, x, y, w, h, rgb):
        for py in range(max(0, y), min(self.height, y + h)):
            for px in range(max(0, x), min(self.width, x + w)):
                self.set_pixel(px, py, *rgb)

    def fill_ellipse(self, cx, cy, rx, ry, rgb):
        for py in range(int(cy - ry), int(cy + ry + 1)):
            for px in range(int(cx - rx), int(cx + rx + 1)):
                if ((px - cx)**2) / (rx**2) + ((py - cy)**2) / (ry**2) <= 1:
                    self.set_pixel(px, py, *rgb)

    def draw_ellipse_outline(self, cx, cy, rx, ry, rgb, thickness):
        # A bit simplistic, but good enough for thick outlines
        for py in range(int(cy - ry - thickness), int(cy + ry + thickness + 1)):
            for px in range(int(cx - rx - thickness), int(cx + rx + thickness + 1)):
                d = ((px - cx)**2) / (rx**2) + ((py - cy)**2) / (ry**2)
                if 1 - (thickness/max(rx, ry)) <= d <= 1 + (thickness/max(rx, ry)):
                    self.set_pixel(px, py, *rgb)

    def fill_polygon(self, points, rgb):
        # Scanline fill
        min_y = min(p[1] for p in points)
        max_y = max(p[1] for p in points)
        for y in range(int(min_y), int(max_y) + 1):
            nodes = []
            for i in range(len(points)):
                p1 = points[i]
                p2 = points[(i + 1) % len(points)]
                if (p1[1] <= y < p2[1]) or (p2[1] <= y < p1[1]):
                    x = p1[0] + (y - p1[1]) * (p2[0] - p1[0]) / (p2[1] - p1[1])
                    nodes.append(x)
            nodes.sort()
            for i in range(0, len(nodes), 2):
                if i + 1 < len(nodes):
                    for x in range(int(nodes[i]), int(nodes[i+1]) + 1):
                        self.set_pixel(x, y, *rgb)

def draw_scene():
    scale = 2
    W, H = 1024 * scale, 1024 * scale
    R = Renderer(W, H)
    
    # 1. Background (Navy/Teal)
    R.fill_rect(0, 0, W, H, (15, 30, 60))
    # Inner panel
    R.fill_rect(60*scale, 60*scale, (1024-120)*scale, (1024-120)*scale, (25, 45, 80))
    
    # 2. Light cone (Yellow)
    # Simple polygon for the light beam
    # Bulb at (512, 95)
    light_poly = [(512*scale, 95*scale), (200*scale, 900*scale), (824*scale, 900*scale)]
    # We want a layered translucent feeling. For now, simple pale yellow.
    R.fill_polygon(light_poly, (255, 250, 200))
    
    # 3. Shelves
    R.fill_rect(90*scale, 430*scale, 844*scale, 10*scale, (200, 200, 200))
    R.fill_rect(90*scale, 760*scale, 844*scale, 10*scale, (200, 200, 200))
    
    # 4. Clock (top right)
    R.fill_ellipse(855*scale, 175*scale, 52*scale, 52*scale, (250, 240, 220))
    # Clock hands at 3 (one up, one right) - just lines
    # Outline
    R.draw_ellipse_outline(855*scale, 175*scale, 52*scale, 52*scale, (50, 50, 50), 6*scale)
    # Hands (just lines)
    # This is a bit hard with current primitives, simplify to just hands as lines
    # For now, omit hands to keep it simple, or just draw them as rectangles.
    R.fill_rect(855*scale, 175*scale, 4*scale, 30*scale, (50, 50, 50)) # up
    R.fill_rect(855*scale, 175*scale, 30*scale, 4*scale, (50, 50, 50)) # right

    # 5. Cake
    # Plate
    R.fill_ellipse(360*scale, 745*scale, 265*scale, 52*scale, (180, 180, 180))
    # Cake body
    R.fill_rect(140*scale, 560*scale, 440*scale, 175*scale, (255, 180, 200))
    # Cake top
    R.fill_ellipse(360*scale, 560*scale, 220*scale, 95*scale, (255, 220, 230))
    
    # Missing slice
    # A clear dark wedge notch cut into top+side around x=470..580
    # Notch polygon
    notch_poly = [(470*scale, 560*scale), (580*scale, 560*scale), (580*scale, 735*scale), (470*scale, 735*scale)]
    R.fill_polygon(notch_poly, (15, 30, 60)) # Navy
    
    # Eyes
    R.fill_ellipse(300*scale, 640*scale, 34*scale, 34*scale, (255, 255, 255))
    R.fill_ellipse(400*scale, 640*scale, 34*scale, 34*scale, (255, 255, 255))
    # Pupils (black, glancing right)
    R.fill_ellipse(320*scale, 640*scale, 10*scale, 10*scale, (0, 0, 0))
    R.fill_ellipse(420*scale, 640*scale, 10*scale, 10*scale, (0, 0, 0))
    
    # 6. Footprints
    # Pairs of small pink ellipses
    foot_x = 600
    for i in range(5):
        R.fill_ellipse(foot_x*scale, (775+i*20)*scale, 10*scale, 15*scale, (255, 180, 200))
        foot_x += 50
        
    # 7. Milk bottle
    R.fill_rect(800*scale, 470*scale, 95*scale, 290*scale, (240, 240, 240))
    
    # 8. Hiding slice
    R.fill_ellipse(915*scale, 670*scale, 55*scale, 75*scale, (255, 180, 200))

    # Downsample
    final_pixels = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r, g, b = 0, 0, 0
            for sy in range(scale):
                for sx in range(scale):
                    idx = ((y * scale + sy) * W + (x * scale + sx)) * 3
                    r += R.pixels[idx]
                    g += R.pixels[idx+1]
                    b += R.pixels[idx+2]
            
            idx = (y * 1024 + x) * 3
            final_pixels[idx] = r // (scale*scale)
            final_pixels[idx+1] = g // (scale*scale)
            final_pixels[idx+2] = b // (scale*scale)
            
    return final_pixels

if __name__ == "__main__":
    output_path = sys.argv[1] if len(sys.argv) > 1 else "output/entry.png"
    dirname = os.path.dirname(output_path)
    if dirname:
        os.makedirs(dirname, exist_ok=True)
    pixels = draw_scene()
    save_png(output_path, 1024, 1024, pixels)

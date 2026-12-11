import zlib
import struct
import math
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

    def draw_circle(self, cx, cy, r, rgb, border_width=0, border_rgb=None):
        for y in range(int(cy - r), int(cy + r + 1)):
            for x in range(int(cx - r), int(cx + r + 1)):
                d2 = (x - cx)**2 + (y - cy)**2
                if d2 <= r**2:
                    if border_width > 0 and d2 > (r - border_width)**2:
                        self.set_pixel(x, y, *border_rgb)
                    else:
                        self.set_pixel(x, y, *rgb)

    def draw_triangle(self, p1, p2, p3, rgb):
        # Very simple bounding box filler
        min_x = min(p1[0], p2[0], p3[0])
        max_x = max(p1[0], p2[0], p3[0])
        min_y = min(p1[1], p2[1], p3[1])
        max_y = max(p1[1], p2[1], p3[1])
        
        for y in range(int(min_y), int(max_y) + 1):
            for x in range(int(min_x), int(max_x) + 1):
                # Barycentric coordinates
                def area(a, b, c):
                    return abs((a[0]*(b[1]-c[1]) + b[0]*(c[1]-a[1]) + c[0]*(a[1]-b[1])) / 2.0)
                
                a = area(p1, p2, p3)
                a1 = area((x, y), p2, p3)
                a2 = area(p1, (x, y), p3)
                a3 = area(p1, p2, (x, y))
                
                if abs(a - (a1 + a2 + a3)) < 1.0:
                    self.set_pixel(x, y, *rgb)

def draw():
    # Render at higher resolution for anti-aliasing
    scale = 2
    width = 1024 * scale
    height = 1024 * scale
    renderer = Renderer(width, height)
    
    # Background (Deep navy)
    for y in range(height):
        for x in range(width):
            renderer.set_pixel(x, y, 10, 20, 40)
    
    # Light cone
    for y in range(0, height // 2):
        cone_w = int(y * 1.0)
        for x in range(width // 2 - cone_w // 2, width // 2 + cone_w // 2):
            # Gradient: warmer at top, cooler at bottom
            val = 220 - (y * 100 // (height // 2))
            renderer.set_pixel(x, y, 255, 230, val)
    
    # Cake (Pink frosted)
    renderer.draw_circle(300*scale, 700*scale, 150*scale, (255, 180, 200), border_width=5*scale, border_rgb=(200, 100, 150))
    # Missing slice (dark gap)
    renderer.draw_triangle((300*scale, 700*scale), (150*scale, 600*scale), (300*scale, 550*scale), (10, 20, 40))
    
    # Eyes on cake
    renderer.draw_circle(250*scale, 650*scale, 20*scale, (255, 255, 255))
    renderer.draw_circle(350*scale, 650*scale, 20*scale, (255, 255, 255))
    
    # Milk carton (right)
    renderer.draw_triangle((700*scale, 500*scale), (800*scale, 500*scale), (750*scale, 800*scale), (220, 220, 220))
    
    # Hiding slice
    renderer.draw_circle(850*scale, 750*scale, 50*scale, (255, 180, 200))
    renderer.draw_circle(830*scale, 730*scale, 10*scale, (0, 0, 0)) # eyes
    
    # Downsample for AA
    final_pixels = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r, g, b = 0, 0, 0
            for sy in range(scale):
                for sx in range(scale):
                    idx = ((y * scale + sy) * width + (x * scale + sx)) * 3
                    r += renderer.pixels[idx]
                    g += renderer.pixels[idx+1]
                    b += renderer.pixels[idx+2]
            
            idx = (y * 1024 + x) * 3
            final_pixels[idx] = r // (scale*scale)
            final_pixels[idx+1] = g // (scale*scale)
            final_pixels[idx+2] = b // (scale*scale)

    output_path = sys.argv[1] if len(sys.argv) > 1 else "output/entry.png"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    save_png(output_path, 1024, 1024, final_pixels)

if __name__ == "__main__":
    draw()

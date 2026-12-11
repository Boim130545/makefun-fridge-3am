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

    def draw_line(self, x1, y1, x2, y2, rgb, thickness):
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy))
        if steps == 0: steps = 1
        x_inc = dx / steps
        y_inc = dy / steps
        x, y = x1, y1
        for _ in range(int(steps) + 1):
            self.fill_ellipse(int(x), int(y), thickness, thickness, rgb)
            x += x_inc
            y += y_inc

    def draw_rect_outline(self, x, y, w, h, rgb, thickness):
        self.draw_line(x, y, x + w, y, rgb, thickness)
        self.draw_line(x + w, y, x + w, y + h, rgb, thickness)
        self.draw_line(x + w, y + h, x, y + h, rgb, thickness)
        self.draw_line(x, y + h, x, y, rgb, thickness)

    def draw_polygon_outline(self, points, rgb, thickness):
        for i in range(len(points)):
            p1 = points[i]
            p2 = points[(i + 1) % len(points)]
            self.draw_line(p1[0], p1[1], p2[0], p2[1], rgb, thickness)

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

def verify(pixels):
    # Sample coordinates (assuming 1024x1024)
    probes = {
        "cherry_red": (200, 500),
        "sponge_yellow": (525, 600),
        "blue_cap": (847, 455),
        "cheese_yellow": (450, 400),
        "egg_cream": (130, 390),
        "slice_eye": (900, 650),
    }
    
    print("Pixel probe results:")
    for name, (x, y) in probes.items():
        if 0 <= x < 1024 and 0 <= y < 1024:
            idx = (y * 1024 + x) * 3
            r, g, b = pixels[idx], pixels[idx+1], pixels[idx+2]
            print(f"  {name} at ({x}, {y}): RGB({r}, {g}, {b})")
        else:
            print(f"  {name} at ({x}, {y}): Out of bounds")

def draw_scene():
    scale = 2
    W, H = 1024 * scale, 1024 * scale
    R = Renderer(W, H)
    
    # Colors
    NAVY = (15, 30, 60)
    DARK_NAVY = (25, 45, 80)
    YELLOW = (255, 250, 200)
    CAKE_PINK = (255, 180, 200)
    CAKE_TOP = (255, 220, 230)
    SPONGE_YELLOW = (250, 230, 180)
    CHERRY_RED = (200, 50, 50)
    BLUE = (50, 100, 200)
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    
    # 1. Background
    R.fill_rect(0, 0, W, H, NAVY)
    R.fill_rect(60*scale, 60*scale, (1024-120)*scale, (1024-120)*scale, DARK_NAVY)

    # 10. Light cone
    # Apex (512, 95), Base at 760, width ~560
    # Soften with 3 layered shades
    for i in range(3):
        # Slightly different shapes/colors
        shade_poly = [(512*scale, 95*scale), (231*scale + i*20*scale, 760*scale), (793*scale - i*20*scale, 760*scale)]
        shade_color = (255, 250, 200 + i*10)
        R.fill_polygon(shade_poly, shade_color)
    
    # Glowing bulb
    R.fill_ellipse(512*scale, 95*scale, 25*scale, 25*scale, (255, 255, 200))
    
    # 7. Upper-shelf items
    # Egg carton
    R.fill_rect(100*scale, 350*scale, 200*scale, 80*scale, WHITE)
    R.draw_rect_outline(100*scale, 350*scale, 200*scale, 80*scale, BLACK, 6*scale)
    for i in range(3):
        R.fill_ellipse((130+i*60)*scale, 390*scale, 20*scale, 25*scale, (250, 240, 230))
    # Cheese
    cheese_poly = [(400*scale, 350*scale), (500*scale, 350*scale), (450*scale, 430*scale)]
    R.fill_polygon(cheese_poly, (255, 230, 50))
    R.draw_polygon_outline(cheese_poly, BLACK, 6*scale)
    # Cheese holes
    R.fill_ellipse(420*scale, 370*scale, 10*scale, 10*scale, (200, 180, 0))
    R.fill_ellipse(460*scale, 390*scale, 8*scale, 8*scale, (200, 180, 0))
    R.fill_ellipse(440*scale, 410*scale, 12*scale, 12*scale, (200, 180, 0))
    # Jar 1
    R.fill_rect(600*scale, 330*scale, 80*scale, 100*scale, (200, 200, 200))
    R.fill_rect(610*scale, 340*scale, 60*scale, 80*scale, (255, 100, 100)) # Content
    R.fill_rect(620*scale, 310*scale, 40*scale, 20*scale, (100, 100, 100)) # Lid
    R.draw_rect_outline(600*scale, 330*scale, 80*scale, 100*scale, BLACK, 6*scale)
    # Jar 2
    R.fill_rect(700*scale, 330*scale, 80*scale, 100*scale, (200, 200, 200))
    R.fill_rect(710*scale, 340*scale, 60*scale, 80*scale, (100, 255, 100)) # Content
    R.fill_rect(720*scale, 310*scale, 40*scale, 20*scale, (100, 100, 100)) # Lid
    R.draw_rect_outline(700*scale, 330*scale, 80*scale, 100*scale, BLACK, 6*scale)
    
    # 9. Shelves
    R.fill_rect(90*scale, 430*scale, 844*scale, 20*scale, (180, 180, 180))
    R.fill_rect(90*scale, 760*scale, 844*scale, 20*scale, (180, 180, 180))

    # 4. Clock
    R.fill_ellipse(855*scale, 175*scale, 52*scale, 52*scale, (250, 240, 220))
    R.draw_ellipse_outline(855*scale, 175*scale, 52*scale, 52*scale, BLACK, 6*scale)
    R.draw_line(855*scale, 175*scale, 855*scale, 145*scale, BLACK, 4*scale)
    R.draw_line(855*scale, 175*scale, 885*scale, 175*scale, BLACK, 4*scale)

    # 5. Cake
    R.fill_ellipse(360*scale, 745*scale, 265*scale, 52*scale, (150, 150, 150)) # Plate
    R.draw_ellipse_outline(360*scale, 745*scale, 265*scale, 52*scale, BLACK, 6*scale)
    
    # Cake body
    R.fill_rect(140*scale, 560*scale, 440*scale, 175*scale, CAKE_PINK)
    R.draw_rect_outline(140*scale, 560*scale, 440*scale, 175*scale, BLACK, 6*scale)
    R.fill_ellipse(360*scale, 560*scale, 220*scale, 95*scale, CAKE_TOP)
    
    # 3. Sponge face (notch)
    # Triangular cut: (470, 560) to (580, 560) to (525, 650)
    notch_poly = [(470*scale, 560*scale), (580*scale, 560*scale), (525*scale, 650*scale)]
    R.fill_polygon(notch_poly, SPONGE_YELLOW)
    R.draw_polygon_outline(notch_poly, BLACK, 6*scale)
    
    # 1. Cherries
    R.fill_ellipse(200*scale, 500*scale, 15*scale, 15*scale, CHERRY_RED)
    R.fill_ellipse(300*scale, 480*scale, 15*scale, 15*scale, CHERRY_RED)
    
    # 2. Frosting drips
    R.fill_ellipse(140*scale, 600*scale, 10*scale, 20*scale, CAKE_PINK)
    R.fill_ellipse(580*scale, 600*scale, 10*scale, 20*scale, CAKE_PINK)
    
    # 4. Eyebrows + mouth
    R.draw_line(280*scale, 610*scale, 320*scale, 630*scale, BLACK, 3*scale)
    R.draw_line(380*scale, 630*scale, 420*scale, 610*scale, BLACK, 3*scale)
    R.draw_line(340*scale, 680*scale, 380*scale, 680*scale, BLACK, 3*scale)
    
    # Eyes
    R.fill_ellipse(300*scale, 640*scale, 34*scale, 34*scale, WHITE)
    R.fill_ellipse(400*scale, 640*scale, 34*scale, 34*scale, WHITE)
    R.fill_ellipse(320*scale, 640*scale, 10*scale, 10*scale, BLACK)
    R.fill_ellipse(420*scale, 640*scale, 10*scale, 10*scale, BLACK)
    
    # 6. Hiding slice
    # Large wedge: 150px tall (600 to 750), 110px wide (850 to 960)
    # Pink top + cream/sponge
    slice_poly = [(850*scale, 600*scale), (960*scale, 600*scale), (960*scale, 750*scale), (850*scale, 750*scale)]
    R.fill_polygon(slice_poly, CAKE_PINK)
    R.fill_rect(850*scale, 650*scale, 110*scale, 20*scale, (255, 230, 180)) # Sponge
    R.draw_polygon_outline(slice_poly, BLACK, 6*scale)
    
    # Eye
    R.fill_ellipse(900*scale, 650*scale, 25*scale, 25*scale, WHITE)
    R.fill_ellipse(890*scale, 650*scale, 10*scale, 10*scale, BLACK) # Looking left
    R.draw_ellipse_outline(900*scale, 650*scale, 25*scale, 25*scale, BLACK, 6*scale)

    # 5. Milk Bottle
    R.fill_rect(800*scale, 470*scale, 95*scale, 290*scale, WHITE)
    R.fill_rect(800*scale, 500*scale, 95*scale, 30*scale, BLUE)
    R.fill_rect(815*scale, 440*scale, 65*scale, 30*scale, BLUE)
    R.draw_rect_outline(800*scale, 470*scale, 95*scale, 290*scale, BLACK, 6*scale)
    
    # Footprints
    foot_x = 600
    for i in range(5):
        R.fill_ellipse(foot_x*scale, (775+i*20)*scale, 10*scale, 15*scale, CAKE_PINK)
        foot_x += 50
    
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
            
    verify(final_pixels)
    return final_pixels

if __name__ == "__main__":
    output_path = sys.argv[1] if len(sys.argv) > 1 else "output/entry.png"
    dirname = os.path.dirname(output_path)
    if dirname:
        os.makedirs(dirname, exist_ok=True)
    pixels = draw_scene()
    save_png(output_path, 1024, 1024, pixels)

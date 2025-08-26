from machine import Pin, SPI
import time
import framebuf
import math, json

def color565(r, g=0, b=0):
    """Return RGB565 color value.

    Args:
        r (int): Red value.
        g (int): Green value.
        b (int): Blue value.
        g001000,b01000,r01000
    """
    if isinstance(r, tuple):
        r, g, b = r
    gb = (g & 0xfc)
    gb_upper = gb >> 5 # 11111100 -> 111
    gb_lower = gb & 31 # 11111100 -> 11100
    return gb_lower << 11 | (b & 0xf8) << 5 | (r & 0xf8) | gb_upper

    
def c_bright(r, g=0, b=0, brightness=100, background=None): # brightness 0-100
    """
    r, g, b: foreground color
    brightness: 0-100
    background: optional (r,g,b) tuple
    Returns 16-bit RGB565
    """
    if isinstance(r, tuple):
        r, g, b = r
    alpha = brightness * 0.01
    if brightness == 100:
        return color565(r, g, b)
    elif brightness <= 0:
        if background:
            return color565(background)
        else:
            return 0
    elif brightness > 100:
        r = min(int(r * alpha),255)
        g = min(int(g * alpha),255)
        b = min(int(b * alpha),255)
        return color565(r, g, b)
    else:
        if background is None:
            # No background: scale brightness by multiplying
            r = int(r * alpha)
            g = int(g * alpha)
            b = int(b * alpha)
            return color565(r, g, b)
        else:
            # Blend over background
            r_bg, g_bg, b_bg = background
            r_out = int(r * alpha + r_bg * (1 - alpha))
            g_out = int(g * alpha + g_bg * (1 - alpha))
            b_out = int(b * alpha + b_bg * (1 - alpha))
            return color565(r_out, g_out, b_out)

    
def brightness_from_light(x,y,light_center,drop_off=100):
    distance = int(math.sqrt((light_center[0]-x)**2+(light_center[1]-y)**2))
    if distance <= 10:
        return 100
    elif distance > drop_off+10:
        return 0
    else:
        distance -= 10
        drop_off += 10
        return int(100*((drop_off-distance)/drop_off))

class ST7796(framebuf.FrameBuffer):
    def __init__(self, spi, dc, cs, rst, width=320, height=480, rotation=0):
        self.spi = spi
        self.dc = dc
        self.cs = cs
        self.rst = rst
        self.width = width
        self.height = height
        self.rotation = rotation

        self.buffer = bytearray(self.width * self.height * 2)
        self.framebuf = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.RGB565)
        super().__init__(self.buffer, width, height, framebuf.RGB565)

        self.dc.init(Pin.OUT, value=0)
        self.cs.init(Pin.OUT, value=1)
        self.rst.init(Pin.OUT, value=1)

        self.reset()
        self.init_display()

    def reset(self):
        self.rst.value(0)
        time.sleep_ms(100)
        self.rst.value(1)
        time.sleep_ms(100)

    def write_cmd(self, cmd):
        self.dc.value(0)
        self.cs.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs.value(1)

    def write_data(self, data):
        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(bytearray([data]) if isinstance(data, int) else data)
        self.cs.value(1)

    def init_display(self):
        self.write_cmd(0x11)  # Sleep out
        time.sleep_ms(120)

        self.write_cmd(0x36)  # Memory Access Control
        self.write_data(0x48)  # MX, BGR (adjust for rotation as needed)

        self.write_cmd(0x3A)  # Interface Pixel Format
        self.write_data(0x55)  # 16 bits / pixel

        self.write_cmd(0x21)  # Inversion ON
        self.write_cmd(0x29)  # Display ON

    def set_window(self, x0, y0, x1, y1):
        self.write_cmd(0x2A)  # Column Address Set
        self.write_data(bytearray([
            x0 >> 8, x0 & 0xFF,
            x1 >> 8, x1 & 0xFF
        ]))
        self.write_cmd(0x2B)  # Row Address Set
        self.write_data(bytearray([
            y0 >> 8, y0 & 0xFF,
            y1 >> 8, y1 & 0xFF
        ]))
        self.write_cmd(0x2C)  # Memory Write

    def show(self, x, y, width, height):
        self.set_window(x, y, x+width-1, y+height-1)
        self.dc.value(1)
        self.cs.value(0)
        for i in range(y, y+height):
            pos = (self.width * i + x) * 2
            self.spi.write(self.buffer[pos:pos+width*2])
        self.cs.value(1)

    def show(self):
        self.show(0, 0, self.width, self.height)
        
    def fill(self, color):
        self.framebuf.fill(color)

    def pixel(self, x, y, color, display=False):
        self.framebuf.pixel(x, y, color)
        if display:
            self.show()

    def text(self, text, x, y, color):
        self.framebuf.text(text, x, y, color)

    def blit_rect(self, x, y, w, h):
        """Draw a rectangle region from framebuffer to screen"""
        if x + w > self.width or y + h > self.height:
            raise ValueError("Rectangle out of bounds")

        self.set_window(x, y, x + w - 1, y + h - 1)

        row_size = self.width * 2  # bytes per row (2 bytes per pixel)
        buf = bytearray(w * h * 2)

        for j in range(h):
            start = ((y + j) * self.width + x) * 2
            end = start + w * 2
            buf[j * w * 2 : (j + 1) * w * 2] = self.buffer[start:end]

        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(buf)
        self.cs.value(1)
    
    def display_raw_streamed(self, filename, x=0, y=0, width=320, height=240):
        row_size = width * 2
        with open(filename, "rb") as f:
            for row in range(height):
                f.seek(row * row_size)
                row_data = bytearray(f.read(row_size))
                buf = framebuf.FrameBuffer(row_data, width, 1, framebuf.RGB565)
                self.blit(buf, x, y+row)

    def display_imagefile(self, filename, x=0, y=0, width=320, height=240):
        row_size = width * 2
        with open(filename, "rb") as f:
            data = bytearray(f.read(height*row_size))
            buf = framebuf.FrameBuffer(data, width, height, framebuf.RGB565)
            self.blit(buf, x, y)

    def display_raw_cropped(self, filename, x=0, y=0, crop_y=100, crop_h=100, width=320):
        row_size = width * 2
        with open(filename, "rb") as f:
            for row in range(crop_y, crop_y + crop_h):
                f.seek(row * row_size)
                row_data = f.read(row_size)
                self.set_window(x, y + (row - crop_y), x + width - 1, y + (row - crop_y))
                self.dc.value(1)
                self.cs.value(0)
                self.spi.write(row_data)
                self.cs.value(1)
    def fancy_fill_rect(self,x,y,w,h,c,light_point=(0,0),drop_off=100):
        for i in range(h-1):
            self.fancy_hline(x,y+i,w,c,light_point,drop_off)
        
    def fancy_rect(self,x,y,w,h,c,light_point=(0,0),drop_off=100):
        w -= 1
        h -= 1
        for i in range(2):
            self.fancy_vline(x+w*i,y,h,c,light_point,drop_off)
        for i in range(2):
            self.fancy_hline(x,y+h*i,w,c,light_point,drop_off)
        
    def fancy_vline(self,x,y,h,c,light_point=(0,0),drop_off=100):
        for i in range(h+1):
            color = c_bright(c[0],c[1],c[2],brightness_from_light(x,y+i,light_point,drop_off))
            self.pixel(x,y+i,color)
        
    def fancy_hline(self,x,y,w,c,light_point=(0,0),drop_off=100):
        for i in range(w+1):
            color = c_bright(c[0],c[1],c[2],brightness_from_light(x+i,y,light_point,drop_off))
            self.pixel(x+i,y,color)
            
    def decode_to_rgb565_buffer(self,hex_string, width, height, color, background=None):
        data = bytes.fromhex(hex_string)
        rgb565_data = bytearray()
        idx = 0
        r = color[0]
        g = color[1]
        b = color[2]
#         print(r,g,b)
        palette = [
            c_bright(r,g,b,0,background),
            c_bright(r,g,b,25,background),
            c_bright(r,g,b,75,background),
            c_bright(r,g,b,100,background)
        ]
        for byte in data:
            for shift in (6, 4, 2, 0):
                if idx >= width * height:
                    break
                val = (byte >> shift) & 0b11
                c = palette[val]
                rgb565_data.append(c & 0xFF)
                rgb565_data.append((c >> 8) & 0xFF)
                idx += 1
        return rgb565_data
    
    def add_sprite(self,x,y,color,sprite_data,background=None):
        hex_width = int(sprite_data[0][:2])
        hex_height = int(sprite_data[0][3:])
        hex_data =  sprite_data[1]
        buf = self.decode_to_rgb565_buffer(hex_data,hex_width,hex_height,color,background)
#         print(buf,'-------------')
        sprite_buf = framebuf.FrameBuffer(buf, hex_width, hex_height, framebuf.RGB565)
        self.blit(sprite_buf,x,y)
        
    def rounded_widget(self,x,y,w,h,core_color,radius=5,center_cords=False,arcpoints=False): # returns center coordinates
        """Returns prepared button bow
        Args:
            x (int): leftmost corner of widget
            y (int): uppermost corner of widget
            w (int): widget width
            h (int): widget height
            core_color (tuple): color of center of widget, tuple -> (r,g,b):0-255 each
            radius (int): corner radius, suggesion do not exceed half of w or h
            center_cords (bul): shifts x,y points to center origin
            arcpoints (bul): displays centers of arcs
            note: outline may not mesh as good with middle when radius is on the larger side
        """
        skipping = 0
        if center_cords:
            x -= round(w/2)
            y -= round(h/2)
        for p in range(2): # loop 1 -> border, loop 2 -> middle
            c = core_color
            color = c_bright(c[0],c[1],c[2], 100 if p else 300)  # p ? 100 : 70
            for i in range(4): # interates for four corners and sides
                offsetx = radius * 2 * ((i+1) % 2) - radius + (i % 2) * w # offset for center of arc x
                offsety = radius * -2 * (i // 2) + radius + (i // 2) * h # offset for center of arc y
                if arcpoints:
                    self.pixel(x+offsetx,y+offsety,0xffff,True)
                if p == 0: # outlining straits
                    if i == 0: # top
                        self.line(x+offsetx,y,x+w-radius,y,color)
                    elif i == 1: # left
                        self.line(x,y+offsety,x,y+h-radius,color)
                    elif i == 2: # right
                        self.line(x+w,y+radius,x+w,y+h-radius,color)
                    elif i == 3: # bottm
                        self.line(x+offsetx,y+h,x+radius,y+h,color)
                else: # ing in center
                    if i == 0:
                        self.fill_rect(x+offsetx,y,w-2*radius,h+1,color)
                        self.line(x+w,y+radius,x+w,y+h-radius,color)
                coordinates = [(400,0)]
                for a in range(90): # drawing points for rounded corners
                    if i < 2: # determinds which quarter arc to complete
                        angle = 180 + a + i * 90
                    else:
                        angle = 360 - a - i * 90
                    roundx = x + offsetx + int(math.cos(math.radians(angle))*radius)
                    roundy = y + offsety + int(math.sin(math.radians(angle))*radius)
                    coordinates.append((roundx,roundy))
                    if not coordinates[-1] == coordinates[-2]:
                        if p == 0: # outlining rounds
                            self.pixel(roundx,roundy,color)
                        else: # ing in arcs and sides
                            self.line(roundx,roundy,roundx,y+h//2,color)
                    else:
                        skipping += 1
            # adjusting for second pass of ing in outline
            radius -= 1
            x += 1
            y += 1
            w -= 2
            h -= 2
        coordinates = 0
#         widget_button = ("widget",x,y,x+w,y+h,ac4)
#         return widget_button
        
    def centered_text_old(self,centerx,centery,text,color,wrap_width=0,offsetx=0,offsety=0):
        """
        Args:
            centerx (int): center x coordinate for text
            centery (int): center y coordinatge for text
            text (str): label to be displayed
            color (int): int from 0 -> 65535
            offsetx (int): x offset off centerx
            offsety (int): y offset off centery
            wrap_width (int): will do multiple lines if nessisary given max pixel width
        """
        if wrap_width:
            max_chars = wrap_width//8
            new_lines = []
            para = text.split()
            word_num = 0
            line = 0
            while word_num < len(para):
                new_lines.append(para[word_num])
                line_length = len(para[word_num])
                word_num += 1
                for word in para[word_num:]:
                    if line_length + len(word) < max_chars: # is not accounting for spaces
                        line_length += len(word)
                        new_lines[line] += " " + word
                        word_num += 1
                    else:
                        break
                line += 1
            for line in range(len(new_lines)):
                text_length = len(new_lines[line])*8
                self.text(new_lines[line],centerx-text_length//2+offsetx,centery-(9*len(new_lines))//2+line*9+offsety,color)
        else:
            text_length = len(text)*8
            self.text(text,centerx-text_length//2+offsetx,centery-4+offsety,color)

    def centered_text(self, centerx, centery, text, color, wrap_width=0, offsetx=0, offsety=0):
        """
        Args:
            centerx (int): center x coordinate for text
            centery (int): center y coordinatge for text
            text (str): label to be displayed
            color (int): int from 0 -> 65535
            offsetx (int): x offset off centerx
            offsety (int): y offset off centery
            wrap_width (int): will do multiple lines if necessary given max pixel width
        """
        if wrap_width:
            max_chars = wrap_width // 8
            new_lines = []

            # Split on explicit newlines first
            paragraphs = text.split("\n")
            for para in paragraphs:
                words = para.split()
                word_num = 0
                while word_num < len(words):
                    # Start new line
                    line = words[word_num]
                    line_length = len(line)
                    word_num += 1

                    # Add more words to the line as long as it fits
                    while word_num < len(words):
                        if line_length + 1 + len(words[word_num]) <= max_chars:
                            line += " " + words[word_num]
                            line_length += 1 + len(words[word_num])
                            word_num += 1
                        else:
                            break
                    new_lines.append(line)
                # Preserve explicit line break between paragraphs
                if para == "" or para.endswith("\n"):
                    new_lines.append("")

            # Draw all lines, centered vertically
            total_lines = len(new_lines)
            for idx, line in enumerate(new_lines):
                text_length = len(line) * 8
                self.text(
                    line,
                    centerx - text_length // 2 + offsetx,
                    centery - (9 * total_lines) // 2 + idx * 9 + offsety,
                    color
                )
        else:
            # No wrapping, just center whole text, preserve \n breaks
            lines = text.split("\n")
            total_lines = len(lines)
            for idx, line in enumerate(lines):
                text_length = len(line) * 8
                self.text(
                    line,
                    centerx - text_length // 2 + offsetx,
                    centery - (9 * total_lines) // 2 + idx * 9 + offsety,
                    color
                )
                
    def task_bar(self,icons,icon_actions=None,bcoords_task=None):
        background = (40,30,30)
        self.fill_rect(0,440,320,40,color565(background))
        icon_spacing = 320//(len(icons))
        for i, icon in enumerate(icons,start=0):
            if icon_actions:
                if icon_actions[i+len(icon_actions)//2]:
                    color = (130,200,250)
                else:
                    color = (130,150,190)
            else:
                color = (130,150,190)
            self.add_sprite(icon_spacing*i+icon_spacing//2-8,446,color,icon,background=background)
            self.centered_text(icon_spacing*i+icon_spacing//2,473,icon[2],color565(color))
        for i in range(len(icons)-1):
            self.vline(icon_spacing*(i+1),443,36,c_bright(180,190,200,60))
            self.vline(icon_spacing*(i+1)-1,444,34,c_bright(180,190,200,30))
            self.vline(icon_spacing*(i+1)+1,444,34,c_bright(180,190,200,30))
        self.hline(0,440,320,c_bright(background,brightness=170))
        self.hline(0,441,320,c_bright(background,brightness=140))
        if icon_actions:
            if not bcoords_task:
                bcoords_task = []
            for x in range(len(icons)):
                bcoords_task.append((icons[x][2],icon_spacing*x,440,icon_spacing*(x+1),480,icon_actions[x]))
            return bcoords_task
                          
    def time_bar(self,rtc,backgorund=0):
        r = rtc.DS3231_ReadTime(mode=2)
        self.fill_rect(0,0,200,10,backgorund)
        self.text(r,6,6,color565(30,250,190))
        
        
    def sprite_text(self,text,x,y,color,background=None):
        with open('variable_font.json', 'r') as f:
            letter_sprites = json.load(f)
            for letter in text:
                if letter != " ":
                    hex_data = letter_sprites[letter]["hex"]
                    hex_width = letter_sprites[letter]["width"]
                    print(letter, hex_width, len(bytes.fromhex(letter_sprites[letter]["hex"])))
                    buf = self.decode_to_rgb565_buffer(hex_data,hex_width,16,color,background)
                    sprite_buf = framebuf.FrameBuffer(buf, hex_width, 16, framebuf.RGB565)
                    self.blit(sprite_buf,x,y)
                    x += hex_width
                else:
                    x += 8
#     def highlight_rect(x,y,w,h,color,background=0):
#         
# 
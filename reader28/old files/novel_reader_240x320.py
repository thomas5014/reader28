from time import sleep
from ili9341 import Display, color565
from machine import Pin, SPI  # type: ignore
from xglcd_font import XglcdFont
import machine, os, sdcard, re
from time import sleep

class 240x320reader (object):
    def __init__():
        self.spi = machine.SPI(0, baudrate=1000000, polarity=0, phase=0, sck=machine.Pin(18), mosi=machine.Pin(19), miso=machine.Pin(16))
        self.sd = sdcard.SDCard(self.spi, machine.Pin(26))
        
        os.mount(self.sd, "/sd")
        
        self.spi = SPI(0, baudrate=40000000, sck=Pin(18), mosi=Pin(19))
        self.display = Display(spi, dc=Pin(21), cs=Pin(17), rst=Pin(20))
        self.backlight = Pin(22, Pin.OUT)
        self.backlight.value(1)
        
        ############### pins
        self.up = Pin(1, Pin.IN, Pin.PULL_UP)
        self.down = Pin(0, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(2, Pin.IN, Pin.PULL_UP)
        
        self.font = XglcdFont('fonts/FixedFont5x8.c', 5, 8)
        self.base_path = "/sd/novels"
    def start_ui(self.display):
        # 
        
    def strip_html_tags(text):
    return re.sub(r"<[^>]*>", "", text)  # Remove HTML tags

    def text_display(i,clean_text):
        display.fill_rectangle(0,0,240,320,color565(0,0,0))
        display.draw_text(220,310,i,font,color565(0,0,255))
        SS = str(clean_text[1100*i:1100*(i+1)])
        display.draw_wrapped_text(5, 5, SS, font, 5, 310, color565(255,255,255))

    def inputs():
        i = 0
        sel_state = None
        if starting:
            starting = False
            return 0, None
        while True:
            if up.value() == 0 or down.value() == 0 or sw.value() == 0:
                if sw.value() == 0:
                    if up.value() == 0:
                        bpressed[0] = bpressed[0] += 1#i += 1 ,0 up
                        bpressed[1] = bpressed[1] = 2
                    elif down.value() == 0:
                        bpressed[0] = bpressed[0] + 1#i += 1 ,0 up
                        bpressed[1] = bpressed[1] = 3
                elif up.value() == 0:
                    bpressed[0] = bpressed[0] + 1#i += 1 ,0 up
                    bpressed[1] = bpressed[1] = 0
                elif down.value() == 0:
                    if bpressed[0] > 0:
                        bpressed[0] = bpressed[0] - 1#i -= 1 ,0 up
                        bpressed[1] = bpressed[1] = 1
                else:
                    bpressed = [0,None]

                if bpressed[0] == 2:
                    if bpressed[1] == 0:
                        i += 1
                    elif bpressed[1] == 1:
                        i -= 1
                    elif bpressed[1] == 2: # escape
                        sel_state = 0
                    elif bpressed[1] == 3: # select
                        sel_state = 1
                    n_page = i
                    return n_page, sel_state
            sleep(0.3)  
            
              

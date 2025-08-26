"""ILI9341 demo (shapes)."""
from time import sleep
from ili9341 import Display, color565
from machine import Pin, SPI  # type: ignore
from xglcd_font import XglcdFont

import machine, os, sdcard, re
from time import sleep

spi = machine.SPI(0, baudrate=2000000, polarity=0, phase=0, sck=machine.Pin(18), mosi=machine.Pin(19), miso=machine.Pin(16))
sd = sdcard.SDCard(spi, machine.Pin(26))  # CS on GP17
os.mount(sd, "/sd")

############### pins
up = Pin(1, Pin.IN, Pin.PULL_UP)
down = Pin(0, Pin.IN, Pin.PULL_UP)
sw = Pin(2, Pin.IN, Pin.PULL_UP)

"""Test code."""
# Baud rate of 40000000 seems about the max
spi = SPI(0, baudrate=100000000, sck=Pin(18), mosi=Pin(19))
display = Display(spi, dc=Pin(21), cs=Pin(17), rst=Pin(20))
backlight = Pin(22, Pin.OUT)
backlight.value(0)

# display.clear(color565(64, 0, 255))

font = XglcdFont('fonts/FixedFont5x8.c', 5, 8)
# font = XglcdFont('fonts/Wendy7x8.c', 7, 8)

base_path = "/sd/novels/Shadow_Slave/Text"

group = "pt00"  # Example group, change as needed
chapter_number = "0001"  # Example chapter number

group_path = base_path + "/" + group

# List all files in the group
chapter_files = os.listdir(group_path)

# Find the first matching file that starts with the chapter_number
matching_file = next((file for file in chapter_files if file.startswith(chapter_number)))
print(f"Matching Files: {matching_file}")

i=00
chap_grop = 0
cpt = 0
starting = True

def strip_html_tags(text):
    return re.sub(r"<[^>]*>", "", text)  # Remove HTML tags

def text_display(i,clean_text):
    display.fill_rectangle(0,0,240,320,color565(0,0,0))
    SS = str(clean_text[1100*i:1100*(i+1)])
    display.draw_wrapped_text(5, 5, SS, font, 5, 310, color565(255,255,255))
    display.draw_text(220,310,f"{i+1}",font,color565(0,0,255))
    return

def inputs(up,down,sw,cpt,n_page):
    global starting
    bpressed = [0,None]
#     print("start cycle",starting)
    i = 0
    sel_state = None
    if starting == True:
        starting = False
#         print("start cycle",starting)
        return 0, None
    print("continuing page#",n_page)
    while True:
        if up.value() == 0 or down.value() == 0 or sw.value() == 0:
#             print("input!")
            if sw.value() == 0:
                print("sw")
                if up.value() == 0:
                    bpressed[0] = bpressed[0] + 1#i += 1 ,0 up
                    bpressed[1] = bpressed[1] = 2
                    print(bpressed,"select")
                elif down.value() == 0:
                    bpressed[0] = bpressed[0] + 1#i += 1 ,0 up
                    bpressed[1] = bpressed[1] = 3
                    print(bpressed,"escape")
            elif up.value() == 0:
                bpressed[0] = bpressed[0] + 1#i += 1 ,0 up
                bpressed[1] = bpressed[1] = 0
                print("next")
            elif down.value() == 0:
                if n_page > 0:
                    bpressed[0] = bpressed[0] + 1#i -= 1 ,0 up
                    bpressed[1] = bpressed[1] = 1
                    print("previous")
            else:
                bpressed = [0,None]
#             print(bpressed)
            if bpressed[0] == 2:
                if bpressed[1] == 0:
                    n_page += 1
                elif bpressed[1] == 1:
                    n_page -= 1
                elif bpressed[1] == 2: # escape
                    sel_state = 0
                elif bpressed[1] == 3: # select
                    sel_state = 1
#                 print("returing")
                return n_page, sel_state
        sleep(0.3)    
        

def start_reader(up,down,sw):
    global cpt
    print(cpt)
    n_page = 0
#     print("start_reader")
    group = f"{chap_grop:02}"  # Example group
    chapter_file = matching_file #"0001_1_Nightmare_Begins.xhtml"  # Example file
#     print(chapter_file)
    file_path = f"{base_path}/{group}/{chapter_file}"
    print(file_path)
    display.fill_rectangle(0,0,240,320,color565(0,0,0))
    with open("/sd/novels/Shadow_Slave/Text/pt00/0001_1_Nightmare_Begins.xhtml", "r") as f:
        clean_text = strip_html_tags(f.readline())
    #             print(clean_text)  # Print cleaned text
        SS = str(clean_text[:1100])
        while True:
            print("looping")
            bstats = inputs(up,down,sw,cpt,n_page)
            print(bstats)
            if bstats[1] == 0:
                cpt += 1
                print("returning")
                return
            if bstats[1] == 1:
                cpt -= 1
                print("returning")
                return
            n_page = bstats[0]
            text_display(n_page,clean_text)
#             else:
#                 if bstats[1] == 0:
#                     # save chapter pos for current novel in novels/.cur nov/OEBPS/Text/save_place
#                 elif bstats[1] == 1:
#                     # find currently selected file and enter it, if chapter run 
 
while True:
    start_reader(up,down,sw)
    print("chapter",cpt)
    sleep(12)
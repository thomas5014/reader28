from time import sleep
import time
from ili9341 import Display, color565
import ili9341
from machine import Pin, SPI, ADC, PWM  # type: ignore
from xglcd_font import XglcdFont
import machine, os, sdcard, re, gc, sys, micropython

def time_us():
    return time.time_ns() // 1000

class ili_reader:
    def __init__(self):
        self.spi2 = SPI(0, baudrate=400000000, sck=Pin(18), mosi=Pin(19))
        self.display = Display(self.spi2, dc=Pin(21), cs=Pin(17), rst=Pin(20),rotation=180)
        self.backlight = Pin(22,Pin.OUT)#PWM(12, 50)
        self.backlight.value(0)
#         self.backlight = PWM(Pin(22))
#         self.backlight.freq(1000)
#         self.brightness = 100
#         self.backlight.duty_u16(int(65535*self.brightness/100))
        self.font = XglcdFont('font/FixedFont5x8.c', 5, 8)
        self.font2 = XglcdFont('font/ArcadePix9x11.c', 9, 11)

        self.spi = machine.SPI(1, baudrate=2000000, polarity=0, phase=0, sck=machine.Pin(14), mosi=machine.Pin(15), miso=machine.Pin(12))
        try:
            self.sd = sdcard.SDCard(self.spi, machine.Pin(13))  # CS on GP17
            os.mount(self.sd, "/sd")
        except:
            self.display.draw_text(10,10,"SD card dectection falt!",self.font2,color565(255,100,0))
        ############### pins
        self.up = Pin(0, Pin.IN, Pin.PULL_UP)
        self.down = Pin(1, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(2, Pin.IN, Pin.PULL_UP)
        self.battery = ADC(Pin(27))
        ###############
        self.base_path = "/sd/novels"
#         self.dir_status = 4 # 1 same dir 2 select 3 escape 4 just load directory
        self.previous_chap = "/sd/novels/Shadow_Slave/Text/pt00/0001_1_Nightmare_Begins.xhtml"
        self.tree_depth = 0
        

    def inputs(self,tab_num,n_items,skip=False): # checks for any of the four input options, loops if no input
        if skip:
            dir_status = "pass"
            return 0, "pass"
        while True:
            if (self.up.value() == 0) or (self.down.value() == 0) or (self.sw.value() == 0): # if any inputs
            
                if self.up.value() == 0 and self.sw.value() == 0: # detects escape input
#                     print("escape")
                    dir_status = "escape"


                elif self.up.value() == 0: # detects up input
#                     print("up")
                    dir_status = "up"
                    tab_num -= 1
                    
                if self.down.value() == 0 and self.sw.value() == 0: # detects select input
#                     print("select")
                    dir_status = "select"
                

                elif self.down.value() == 0: # detects down input
#                     print("down")
                    dir_status = "down"
                    tab_num += 1
                    
            else:
                dir_status = "none"


            if dir_status != "none":
                if tab_num >= 0 and tab_num < (n_items):
#                     print("leaving input loop",dir_status,skip,tab_num)
                    return tab_num, dir_status
                else:
                    if tab_num < 0:
                        tab_num = 0
                    elif tab_num > (n_items-1):
                        tab_num = n_items-1
            
            sleep(0.1)
#             print("no input")


    def get_cur_dir(self,directory="/sd/novels"): # finds current dir elements
        try:
            raw_files = os.listdir(directory)
            files = [string for string in raw_files if "._" not in string]
            files.sort()
#             print(files)
        except Exception as e:
            directory = directory[:directory.rfind("/")]
            print("error with selected directory")
            self.display.draw_text(0,310,f"error:{e}",self.font,color565(255,0,0))
        return files
            
            
    def draw_tab(self,spacing,string,num,selected=False): # draws selectable tab
        y = spacing * 22

        try:
            if string.endswith(".xhtml"):
                string = string.split('_', 1)[1]
                string = string.rpartition('.')[0]
        except:
            print("too weird")

        if len(string) > 28:
            tsize = self.font
        else:
            tsize = self.font2
        if selected: # alter colors if selected
            backround = color565(150,100,200)
            c = color565(230,255,200)
            self.display.fill_rectangle(7,7+y,226,15,color565(150,100,200))
        else:
            backround = color565(40,40,40)
            self.display.fill_rectangle(7,7+y,226,15,color565(40,40,40))
            c = color565(10,130,255)

        self.display.draw_rectangle(5,5+y,230,19,color565(70,70,70))
        self.display.draw_text(9,9+y,string,tsize,c,backround)
        self.display.draw_text(220,10+y,str(num),self.font,c,backround)
        
        
    def draw_dir(self,directory,page_data,dir_status):
#         print("draw_dir starts",directory)
        tab_num, prev_tab, prev_nitem, files = page_data
        n_items = len(files)
        max_vis = 13
        item_set = (tab_num // max_vis) * max_vis
        
        while True:
            if tab_num > max_vis-2: # prepare for pagewrap
                if tab_num > prev_tab and tab_num % max_vis == 0: # going down list
                    dir_status = "pass"
                    prev_tab = 0
                    print(tab_num % max_vis)
                if tab_num < prev_tab and tab_num % max_vis == max_vis-1: # going up list
                    dir_status = "pass"
                    prev_tab = max_vis-1
                    print(tab_num % max_vis)
                    
            if dir_status not in ["down","up"]: # redraw all visible tabs
                print("new dir")
                r_temp = min(max_vis, n_items - item_set)

                if prev_nitem > r_temp:
                    rm_height = prev_nitem
                else:
                    rm_height = r_temp
                self.display.fill_rectangle(0, 0, 240, 7 + 22 * rm_height, color565(0, 0, 0))
                print(r_temp,"r_temp")
                for i in range(r_temp):
                    sel = (i + item_set == tab_num)
                    self.draw_tab(i, files[i + item_set], i + 1 + item_set, sel)
                
                page_data = [tab_num, prev_tab, prev_nitem, files]
                if dir_status == "select":
                    directory = self.filesystem(directory,page_data)
                elif dir_status in ["escape",'pass']:
                    prev_tab = tab_num
                    return prev_tab, prev_nitem

            else: # redraw only current and previous tabs
                print("simple nav")
                
                item_set = (prev_tab // max_vis) * max_vis
                i = prev_tab - item_set
                self.draw_tab(i, files[prev_tab], prev_tab + 1) # pre tab undo

                item_set = (tab_num // max_vis) * max_vis
                i = tab_num - item_set 
                self.draw_tab(i, files[tab_num], tab_num + 1, True) # current tab draw
                
                prev_tab = tab_num
                return prev_tab, prev_nitem
       
       
       
    def filesystem(self,directory,page_data,skip=False):
#         print("filesystem starts",self.dir_status)
        tab_num, prev_tab, prev_nitem, files = page_data
        n_items = len(files)
        while True:
            tab_num, dir_status = self.inputs(tab_num,n_items,skip)
#             print(self.tree_depth)
            
            if dir_status not in ["down","up"]:
                if dir_status == "select": # select
                    directory = str(directory)+"/"+str(files[(tab_num)])
                    tab_num = 0
                    prev_tab = 0
                    files = self.get_cur_dir(directory)
                    print(directory)
                    page_data = [tab_num, prev_tab, prev_nitem, files]
#                     self.tree_depth += 1
                    self.draw_dir(directory,page_data,dir_status)
                    
                if dir_status == "escape": # escape
                    if directory != self.base_path:
                        return
                    
                if dir_status == "pass":
                    print("passing")
                    skip = False
                    files = self.get_cur_dir(directory)
                    page_data = [tab_num, prev_tab, prev_nitem, files]
                    self.draw_dir(directory,page_data,dir_status)
                    
            elif dir_status in ["down","up"]:
                page_data = [tab_num, prev_tab, prev_nitem, files]
                prev_tab, prev_nitem = self.draw_dir(directory,page_data,dir_status)
            
        
    def dir_shift(self,directory,files):
        if directory != self.base_path:
            if dir_status == "escape":
                directory = directory[:directory.rfind("/")]
        if dir_status == "select":
            directory = str(directory)+"/"+str(files[(tab_num-1)])
            
        return directory
    
    def start(self):
        files = self.get_cur_dir()
        self.filesystem("/sd/novels",[0,0,13,files],True) 

r = ili_reader()
# r.draw_dir("/sd/novels",[1,0,1])
# prev = time.time() + 10
# times = 0
# print(prev,time.time())
# while time.time() < prev:
#     r.get_cur_dir("/sd/novels")
#     times += 1
# print(times,"times")
#
r.start()
# print(r.inputs(0,10))
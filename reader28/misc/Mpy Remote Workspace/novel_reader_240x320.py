from time import sleep
from ili9341 import Display, color565
from machine import Pin, SPI, ADC, PWM  # type: ignore
from xglcd_font import XglcdFont
import machine, os, sdcard, re
import time

def time_us():
    return time.time_ns() // 1000


class ili_reader:
    def __init__(self):
#         self.spi1 = machine.SPI(0, baudrate=1000000, polarity=0, phase=0, sck=machine.Pin(18), mosi=machine.Pin(19), miso=machine.Pin(16))
#         self.sd = sdcard.SDCard(self.spi1, machine.Pin(26)
        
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
        self.up = Pin(1, Pin.IN, Pin.PULL_UP)
        self.down = Pin(0, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(2, Pin.IN, Pin.PULL_UP)
        self.battery = ADC(Pin(27))
        ###############
        self.base_path = "/sd/novels/Shadow_Slave/Text/pt04"
#         print(os.listdir(self.base_path))
        self.starting = True
        self.n_page = 0
        self.prev = time.time() - 100
        self.p_rst = False
        self.cycle = 0.01
#         self.display.draw_rectangle(40,40,20,20,color565(0,0,255))
        
    def dir_display(self,directory,selected):
        print(directory)
        try:
            #raw_files = os.listdir(directory)
            #files = [string for string in raw_files if "._" not in string]
            #files.sort()
            files = ["akljkdlfsjklfadjdfkls"] * 15
            n_items = len(files)
            max_vis = 12
            spacing = 22
            buf_list = []
            print(selected, max_vis)
            if selected > (max_vis-2):
                offset = selected - (max_vis-1)
            else:
                offset = 0
            print(offset)
            for idx, string in enumerate(files[offset:offset + max_vis], start=offset):
                if selected == idx: # selected box
                    backround = color565(150,100,200)
                    self.display.fill_rectangle(7,7+spacing*(idx-offset),226,15,color565(150,100,200))
#                     self.display.draw_pixel(7,7+spacing*(idx-offset),color565(0,0,0))
                    c = color565(230,255,200)
                else:
                    backround = color565(40,40,40) # norm colors
#                     self.display.draw_pixel(7,7+spacing*(idx-offset),color565(200,200,200))
                    self.display.fill_rectangle(7,7+spacing*(idx-offset),226,15,color565(40,40,40))
                    c = color565(10,130,255)
                if re.search(r"\.xhtml$", string):
                    f = self.font
                else:
                    f = self.font2
                self.display.draw_rectangle(5,5+spacing*(idx-offset),230,19,color565(70,70,70))
                self.display.draw_text(9,9+spacing*(idx-offset),string,f,c,backround)
                self.display.draw_text(220,10+spacing*(idx-offset),str(idx+1),self.font,c,backround)

            t = time_us()
            self.display.draw_wrapped_text(5,285,f"{directory}",self.font,5,310,color565(230,200,20))
            print("dt", time_us() - t)
            
            return files[selected],(n_items-1)
        except OSError as error:
            print(error)
            self.display.draw_text(10,10,str(error),self.font2,color565(250,0,0))
            return directory,selected
        
    def read_battery_v(self):
        voltage = self.battery.read_u16()*6.6/65535
        percent = round((voltage-2.8)*1000/(4.2-2.8))
        if percent < 15:
            c = [255,100,100]
        else:
            c = [100,100,255]
        self.display.draw_text(10,310,f"{voltage:.3} {percent/10}%",self.font,color565(c[0],c[1],c[2]))
        
    def start_reader(self):
        print("temp")  # borders and titles
#         print(os.listdir(self.base_path))
        input_dir = self.base_path
        sel = [0,None]
        while True:
#             print(os.listdir("sd/novels"))
            if sel[1] == 0:
                input_dir = f"{input_dir}/{output_dir[0]}"
                self.display.fill_rectangle(0,0,240,320,color565(0,0,0))
                self.read_battery_v()
                self.p_rst =True
                self.n_page = 0
                sel[0] = 0
            if sel[1] == 1:
                input_dir = input_dir[:input_dir.rfind("/")]
                self.display.fill_rectangle(0,0,240,320,color565(0,0,0))
                self.read_battery_v()
                self.p_rst = True
                sel[0] = 0
            if re.search("stop.txt", input_dir):
                os.umount("/sd")
                self.display.fill_rectangle(0,0,240,320,color565(0,0,0))
                self.display.display_off()
                print("turning off")
                self.backlight.value(1)
                return
            if re.search(r"\.xhtml$", input_dir):
                with open(input_dir, "r") as f:
                    clean_text = self.strip_html_tags(f.read())  # Read full content
                    print("Length of clean_text:", len(clean_text))  # Debugging print
                    print("First 100 chars:", clean_text[:100])  # Print sample content
                    self.text_display(clean_text)  # Pass full text
                self.cycle = 0.6
            else:
                output_dir = self.dir_display(input_dir,sel[0])
                self.cycle = 0.1
            sel = self.inputs(output_dir[1])
#             print(sel)
        
    def strip_html_tags(self, text):
        return re.sub(r"<[^>]*>", "", text)  # Remove HTML tags

    def text_display(self,clean_text):
        self.display.fill_rectangle(0,0,240,320,color565(0,0,0))
        self.display.draw_text(220,310,str(self.n_page+1),self.font,color565(0,0,255))
        self.read_battery_v()
#         print(self.n_page)
        b_range = 1050*(self.n_page)
        t_range = 1050*(self.n_page+1)
#         print(f"{b_range}:{t_range}")
        SS = str(clean_text[b_range:t_range])
        self.display.draw_wrapped_text(5, 5, SS, self.font, 5, 310, color565(255,255,255))
        return

    def inputs(self,lim):
        bpressed = [0,None]
        sel_state = None
#         if self.starting:
#             self.starting = False
#             return 0, None
        if self.p_rst:
            self.n_page = 0
            self.p_rst = False
            print('page reset')
        while True:
            if self.prev+100 < time.time():
                self.read_battery_v()
                self.prev = time.time()
            skip = False
            if self.up.value() == 0 or self.down.value() == 0 or self.sw.value() == 0:
#                 print("input!")
                if self.sw.value() == 0:
                    if self.up.value() == 0:
                        bpressed[0] = bpressed[0] + 1 #i += 1 ,0 up
                        bpressed[1] = bpressed[1] = 2
                    elif self.down.value() == 0:
                        bpressed[0] = bpressed[0] + 1#i += 1 ,0 up
                        bpressed[1] = bpressed[1] = 3
                elif self.up.value() == 0:
                    bpressed[0] = bpressed[0] + 1 #i += 1 ,0 up
                    bpressed[1] = bpressed[1] = 0
#                     print("up")
                elif self.down.value() == 0:
                    bpressed[0] = bpressed[0] + 1#i -= 1 ,0 up
                    bpressed[1] = bpressed[1] = 1
#                     print("down")
                else:
                    bpressed = [0,None]
#                 print(bpressed)
                if bpressed[0] == 2:
                    if bpressed[1] == 0:
                        if self.n_page < lim:
                            self.n_page += 1
                        else:
                            skip = True
                    elif bpressed[1] == 1:
                        if self.n_page > 0:
                            self.n_page -= 1
                        else:
                            skip = True
#                             print("skipping")
                    elif bpressed[1] == 2: # escape
                        sel_state = 0
                    elif bpressed[1] == 3: # select
                        sel_state = 1
#                     print(skip)
                    if not skip:
                        skip = False
                        return [self.n_page, sel_state]
                    bpressed = [0,None]
                    
#             sleep(self.cycle)
#             print("cycle")
    def brightness(self,b):
        self.backlight.freq(500)
        self.backlight.duty(b)
        

    def blocktest(self):
        buffer_list = []
        
        # Append horizontal and vertical lines with buffered drawing
        buffer_list.append(self.display.draw_hline(10, 20, 50, 0xFFFF, buffered=True))
        buffer_list.append(self.display.draw_hline(30, 40, 100, 0xF800, buffered=True))
        buffer_list.append(self.display.draw_hline(40, 45, 60, color565(154, 181, 255), buffered=True))
#         self.display.draw_vline(10, 18, 50, color565(0, 0, 255), buffered=False)
        buffer_list.append(self.display.draw_vline(10, 18, 50, color565(0, 0, 255), buffered=True))

        # Get buffered data from draw_rectangle
        rect_buffer = self.display.draw_rectangle(100, 35, 100, 200, color565(0, 200, 200), buffered=True)
        
        if rect_buffer:  # Ensure it's not None
            buffer_list.extend(rect_buffer)

        # Remove None values
        buffer_list = [b for b in buffer_list if b is not None]

        # Flush buffered data to display
        self.display.flush_buffer(buffer_list)


#         x, y, w, line = self.display.draw_hline(10,10,10,color565(0,0,255), buffered=True)
#         print(x,y,w,line)
#         self.display.block(x, y, x + w - 1, y, line)
#         data = line
#         self.display.block(0,0,200,200,data)
#         buf = self.display.draw_line(10,10,30,10,color565(0,0,255))
#         self.display.block(9,9,31,11,buf)
        
            
    
# import gc
# gc.collect()
# print(gc.mem_free())
# v = bytearray(90000)
# print(gc.mem_free())
# v = bytearray(30000)
# print(gc.mem_free())
# print("hello")
              
r = ili_reader()
r.start_reader()
# r.blocktest()
print("done")
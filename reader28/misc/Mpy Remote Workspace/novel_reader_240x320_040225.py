from time import sleep
from ili9341 import Display, color565
import ili9341
from machine import Pin, SPI, ADC, PWM  # type: ignore
from xglcd_font import XglcdFont
import machine, os, sdcard, re
import time
import gc, sys, micropython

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
        self.page_num = 0
        self.directory = self.base_path
        self.dir_status = "select"
        self.prev_page = 0
        self.prev_nitem = 0
        self.previous_chap = "/sd/novels/Shadow_Slave/Text/pt00/0001_1_Nightmare_Begins.xhtml"

        
    def inputs(self): # checks for any of the four input options, loops if no input
        self.dir_status = "same"
        button = 0 # idk what name
        while True:
            if (self.up.value() == 0) or (self.down.value() == 0) or (self.sw.value() == 0):
                if self.up.value() == 0 and self.sw.value() == 0: # detects combined input outdir
                    if self.directory != self.base_path:
                        self.directory = self.directory[:self.directory.rfind("/")]
                        self.page_num = 0
                        self.dir_status = "escape"
                        button = 1
                            
                elif self.down.value() == 0: # detects solo input
                    if self.page_num<(self.n_items-1):
                        self.page_num += 1
                        button = 1
                        
                if self.down.value() == 0 and self.sw.value() == 0: # detects combined input indir ... select
                    print(self.files[(self.page_num-1)],self.page_num)
                    self.directory = str(self.directory)+"/"+str(self.files[(self.page_num-1)])
                    self.page_num = 0
                    self.dir_status = "select"
                    button = 1
                    
                elif self.up.value() == 0: # detects solo input
                    if self.page_num>0:
                        self.page_num -= 1
                        button = 1
                        
            else:
                button = 0 # idk what name
               
            if button == 1:
                print("returning---")
                return
            sleep(0.1)
            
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
        if selected:
            backround = color565(150,100,200)
            c = color565(230,255,200)
            self.display.fill_rectangle(7,7+y,226,15,color565(150,100,200))
        else:
            backround = color565(40,40,40)
            self.display.fill_rectangle(7,7+y,226,15,color565(40,40,40))
            c = color565(10,130,255)
            
        #self.mem("XX-1")
        self.display.draw_rectangle(5,5+y,230,19,color565(70,70,70))
        #self.mem("XX-2")
        self.display.draw_text(9,9+y,string,tsize,c,backround)
        #self.mem("XX-3")
        self.display.draw_text(220,10+y,str(num),self.font,c,backround)
        
        #gc.collect()
        #ili9341.letter_cache = {}
        #self.mem("adt")
    
    def get_cur_dir(self): # updates directory dependet variables
        try:
            raw_files = os.listdir(self.directory)
            self.files = [string for string in raw_files if "._" not in string]
            self.files.sort()
            print(self.files)
            self.n_items = len(self.files)
        except:
            self.directory = self.directory[:self.directory.rfind("/")]
            print("error with selected directory")
            self.display.draw_text(0,310,"error with selected directory",self.font,color565(255,0,0))
        
    
    def draw_dir(self):
        max_vis = 13
        item_set = (self.page_num // max_vis) * max_vis
        if self.page_num > max_vis-2:
            if self.page_num>self.prev_page and self.page_num%max_vis == 0:
                self.dir_status = "select"
                print(self.page_num%max_vis)
            if self.page_num<self.prev_page and self.page_num%max_vis == max_vis-1:
                self.dir_status = "select"
                print(self.page_num%max_vis)

        if self.dir_status in ["select","escape"]:
            print("new dir")
            self.get_cur_dir()
            #self.mem("agcd")
            self.r_temp = min(max_vis, self.n_items - item_set)

            if self.prev_nitem > self.r_temp:
                rm_height = self.prev_nitem
            else:
                rm_height = self.r_temp
            self.display.fill_rectangle(0, 0, 240, 7 + 22 * rm_height, color565(0, 0, 0))
            #self.mem("-----x")
            for i in range(self.r_temp):
                sel = (i + item_set == self.page_num)
                self.draw_tab(i, self.files[i + item_set], i + 1 + item_set, sel)
            #self.mem("----y")

        elif self.dir_status == "same":
            #self.mem("same")
            item_set = (self.prev_page // max_vis) * max_vis
            i = self.prev_page - item_set
            self.draw_tab(i, self.files[self.prev_page], self.prev_page + 1)

            item_set = (self.page_num // max_vis) * max_vis
            i = self.page_num - item_set
            self.draw_tab(i, self.files[self.page_num], self.page_num + 1, True)

        self.prev_page = self.page_num
        self.prev_nitem = self.r_temp
    
    def start(self):
        #self.mem("start")
        self.get_cur_dir() # checks files in current directory 
        while True:
            #self.mem("loop")
            if not self.files:
                self.get_cur_dir()
            self.draw_dir() # draws tabs for directory path on connected sd card
            #self.mem("adraw")
            self.inputs() # loops until input
            #self.mem("ainputs")
            print(self.dir_status,self.directory,self.page_num) # debug
            if self.dir_status == "select":
                self.read_battery_v()
                print("a selection has been made", self.directory, gc.mem_free())
                if re.search(r"\.xhtml$", self.directory): # searchs for if directory string ends as a .xhtml file
                    self.previous_chap = self.display_chapter(self.directory)
                    
                if re.search(r"stop.txt$", self.directory): # searchs for if directory string ends in txt file labeled as stop.txt
                    print("death")
                    os.sync()
                    os.umount("/sd")
                    self.display.draw_text(0,310,"safe now",self.font,color565(250,200,100))
                    sleep(1)
                    self.display.display_off()
                    self.backlight.value(1)
                    break
                
                if re.search(r"save_place.txt$", self.directory):
                    print("so you've forgotten")
                    chapter = self.read_savepoint(self.directory)
                    self.previous_chap = self.display_chapter(chapter)
                               
            elif self.dir_status == "escape":
#                 print("new stuff beyond")
                self.read_battery_v()
                if re.search(r"\Text", self.directory):
                    print("save stuff at this point")
#                     directory = f"{self.directory}/save_place.txt"
#                     self.save_chapter(directory)
                    
                    
    def mem(self, w):
        gc.collect()
        print("M***", w, gc.mem_free())
        micropython.mem_info()
        
    def extract_chapter_parts(self, filepath):
        title = None
        h1 = None
        body_lines = []
        in_body = False
        
        try:
            #self.mem("extract")
            print("going to extract chapter", filepath)
            with open(filepath, 'r') as f:
#                 print(f.read())
                print("File size:", os.stat(filepath)[6], "bytes")
#                 f=f.split('\n')
                while True:
                    line = f.readline()
                    if not line:
                        break
                #for line in f.readlines():
                    line = line.strip()
                    if not line:
                        continue  # skip empty lines
                    sleep(0.00001)

                    line_lower = line.lower()

                    if not title and "<title>" in line_lower:
                        start = line_lower.find("<title>") + 7
                        end = line_lower.find("</title>")
                        title = line[start:end]

                    if "<body" in line_lower:
                        in_body = True

                    if in_body:
                        if not h1 and "<h1>" in line_lower:
                            h1_start = line_lower.find("<h1>") + 4
                            h1_end = line_lower.find("</h1>")
                            h1 = line[h1_start:h1_end]

                        pos = 0
                        while True:
                            p_start = line_lower.find("<p", pos)
                            if p_start == -1:
                                break
                            p_start_end = line.find(">", p_start)
                            if p_start_end == -1:
                                break
                            p_end = line_lower.find("</p>", p_start_end)
                            if p_end == -1:
                                break
                            paragraph = line[p_start_end+1:p_end].strip()
                            if paragraph:
                                body_lines.append(paragraph)
                            pos = p_end + 4

                    if "</body>" in line_lower:
                        print("extract chapter: breaking!")
                        break

        except Exception as e:
            print("oops sd prob:", e)
            sys.print_exception(e)
            self.display.draw_text(0,310,"oops sd prob",self.font,color565(255,0,0))
            self.directory = self.directory[:self.directory.rfind("/")]
            return None, None, []
        
        print("extract chapter: returning", gc.mem_free())
        return title, h1, body_lines


    def display_chapter(self,chapter_dir,invert_color=False):
        self.files = None
        r.reset_pages()
        title, h1, body = self.extract_chapter_parts(chapter_dir)
        print(title,h1, body)
        prev_dir = chapter_dir
        page = 1
        if invert_color:
            background = color565(200,200,200)
            text_color = color565(0,0,0)
        else:
            background = color565(0,0,0)
            text_color = color565(255,180,180)
            
        while True:
            r.get_page(title, body, page_num=page, txt_color=text_color, background=background)
            self.n_items = len(self.page_starts)
            self.inputs()
            page = self.page_num + 1
            self.display.fill_rectangle(0,0,240,320,background)
            if prev_dir != self.directory:
                return prev_dir
            
    def reset_pages(self):
        self.page_starts = []
    
    def build_pages(self, title, body_lines,background=0):
        self.page_starts = []
        max_height = 315
        total_paragraphs = len(body_lines)
        paragraph_offset = 0
        current_para = 0

        while current_para < total_paragraphs:
            temp_offset = 0
            temp_para = current_para

            if current_para == 0:
                num_lines = self.display.draw_wrapped_text(10, 0, title, self.font2, 0, 200, color565(100,100,255), simulate=True)
                temp_offset = 12 * num_lines + 4

            while temp_para < total_paragraphs:
                self.display.draw_rectangle((240//(total_paragraphs-5))*temp_para,314,3,5,color565(0,255,0))
                paragraph = body_lines[temp_para]
                needed_lines = self.display.draw_wrapped_text(0, temp_offset, paragraph, self.font, 0, 310, color565(255,180,180), simulate=True)
                needed_space = 10 * needed_lines + 7

                if temp_offset + needed_space > max_height:
                    break

                temp_offset += needed_space
                temp_para += 1

            self.page_starts.append(current_para)
            current_para = temp_para

        # Finally, add one last entry to mark the end
        self.page_starts.append(total_paragraphs)
        self.display.fill_rectangle(0,0,240,320,background)

    def get_page(self, title, body_lines, page_num, txt_color, background=0):
        print("page number:",page_num)
        page_num = int(page_num)
        
        if background:
            wrap_offset = 1
        else:
            wrap_offset = 0

        if not self.page_starts:
            self.build_pages(title, body_lines, background)

        if page_num < 1 or page_num >= len(self.page_starts):
            print("Invalid page number!")
            self.display.draw_text(0,312,"Invalid page number!",self.font,color565(250,0,0),background=background)
            return

        start_para = self.page_starts[page_num - 1]
        end_para = self.page_starts[page_num]

        paragraph_offset = 0

        if page_num == 1:
            num_lines = self.display.draw_wrapped_text(10, 0, title, self.font2, 0, 200, color565(100,100,255),background=background)
            paragraph_offset = 12 * num_lines + 4

        for idx in range(start_para, end_para):
            paragraph = body_lines[idx]
            num_lines = self.display.draw_wrapped_text(wrap_offset, paragraph_offset, paragraph, self.font, 0, 315, txt_color,background=background)
            paragraph_offset += 10 * num_lines + 7

        x = 240-(len(f"{page_num}/{len(self.page_starts)}")*6)
        self.display.draw_text(x,310,f"{page_num}/{len(self.page_starts)-1}",self.font,color565(255,90,90),background=background)

    def read_battery_v(self):
        voltage = self.battery.read_u16()*6.6/65535
        percent = round((voltage-2.8)*1000/(4.2-2.8))
        if percent < 15:
            c = [255,100,100]
        else:
            c = [100,100,255]
        self.display.draw_text(00,300,f"{voltage:.3} {percent/10}%",self.font,color565(c[0],c[1],c[2]))

    def save_chapter(self,directory):
        new_line = self.previous_chap
        with open(directory, 'r') as f:
            lines = f.readlines()

        if lines:
            # Show what you're replacing
            print('Replacing:')
            print('OLD:', lines[0].strip())  # strip() to remove \n when printing
            print('NEW:', new_line)

            # Actually replace
            lines[0] = f'{new_line}'
        else:
            print('File was empty, adding new line.')
            lines.append(directory)

        # Now save it back
        with open(directory, 'w') as f:
            for line in lines:
                f.write(line)
                
    def read_savepoint(self,directory):
        return open(directory).read()
    
    def disply_sdimage(self):
        self.display.draw_image("/sd/novels/Shadow_Slave/OEBPS/Images/0000_01365-shadow-slave.jpg")

        
r = ili_reader()
# r.inputs()
# r.draw_tab(0,"there once was a dumb guy",0,True)
# r.draw_dir()
r.start()
# r.disply_sdimage()
# print(r.extract_chapter_parts("/sd/novels/Shadow_Slave/Text/pt06/0605_605_Hideous_Demon.xhtml"))
# r.save_chapter("/sd/novels/Shadow_Slave/Text/save_place.txt")
from time import sleep
import RTC_DS3231
import time
from ili9341 import Display, color565
import ili9341
from machine import Pin, SPI, ADC, PWM  # type: ignore
from xglcd_font import XglcdFont
import machine, os, sdcard, re, gc, sys, micropython
machine.freq(210000000)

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
        self.display.draw_text(0,310,"Rev4.1, Welcome",self.font,color565(250,200,100))
        self.rtc = RTC_DS3231.RTC(scl_pin=9, sda_pin=8, port=0)
        r = self.rtc.DS3231_ReadTime()
        print(r)
        ############### pins
        self.up = Pin(0, Pin.IN, Pin.PULL_UP)
        self.down = Pin(1, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(2, Pin.IN, Pin.PULL_UP)
        self.battery = ADC(Pin(27))
        ###############
        self.base_path = "/sd/novels"
        
    def inputs(self):
        while True:
            if (self.up.value() == 0) or (self.down.value() == 0) or (self.sw.value() == 0): # if any inputs
            
                if self.up.value() == 0 and self.sw.value() == 0: # detects escape input
                    return "escape"


                elif self.up.value() == 0: # detects up input
                    return "up"

                if self.down.value() == 0 and self.sw.value() == 0: # detects select input
                    return "select"
                

                elif self.down.value() == 0: # detects down input
                    return "down"
            
            sleep(0.1)
            
            
    def get_cur_dir(self,directory="/sd/novels"): # finds current dir elements
        try:
            raw_files = os.listdir(directory)
            files = [string for string in raw_files if "._" not in string]
            files.sort()
            return files
        except Exception as e:
            print("error with selected directory",directory)
            self.display.draw_text(0,310,f"error:{e}",self.font,color565(255,0,0))
            directory = directory[:directory.rfind("/")]
            self.get_cur_dir(directory)
            
    
    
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
            self.display.fill_hrect(7,7+y,226,15,color565(150,100,200))
        else:
            backround = color565(40,40,40)
            self.display.fill_hrect(7,7+y,226,15,color565(40,40,40))
            c = color565(10,130,255)

        self.display.draw_rectangle(5,5+y,230,19,color565(70,70,70))
        self.display.draw_text(9,9+y,string,tsize,c,backround)
        self.display.draw_text(220,10+y,str(num),self.font,c,backround)


    def draw_dir(self,files,tab_num=[(0,time_us())],full_refresh=False):
        max_vis = 13
        if tab_num[-1][0] > max_vis-1: # add offset if > max_vis
            tab_shift = (tab_num[-1][0]//max_vis)*max_vis
        else:
            tab_shift = 0
        
        if not full_refresh: # ingore if already fullrefresh
            if tab_num[-1][0]>tab_num[-2][0] and (tab_num[-2][0]%max_vis)==max_vis-1: # finds if page redraw needed when going down
                print(tab_num[-2][0])
                print("refresh for down")
                full_refresh = True
                self.display.fill_rectangle(0, 0, 240, 7 + 22 * min(len(files),13), color565(0, 0, 0))
            elif tab_num[-1][0]<tab_num[-2][0] and (tab_num[-1][0]%max_vis)==max_vis-1: # finds if page redraw needed when going up
                print(tab_num[-1][0])
                print("refresh for up")
                full_refresh = True
        
        if full_refresh:
            print("full refresh",tab_shift)
            ran = min(len(files)-tab_shift,max_vis)
            print("range",ran)
            for i in range(ran):
                self.draw_tab(i,files[i+tab_shift],i+1+tab_shift, i+tab_shift == tab_num[-1][0])
                
        else:
            if tab_num[-2][0] > max_vis-1: # finds find prev selected tab local
                prev_tab = tab_num[-2][0]-((tab_num[-2][0]//max_vis)*max_vis)
            else:
                prev_tab = tab_num[-2][0]
            self.draw_tab(prev_tab,files[tab_num[-2][0]],prev_tab+1+tab_shift,False)
            cur_tab = tab_num[-1][0]-tab_shift # draws cur selected tab
            self.draw_tab(cur_tab,files[tab_num[-1][0]],cur_tab+1+tab_shift,True)

     
    def file_navigation(self,directory="/sd/novels"):
        tab_num = []
        files = self.get_cur_dir(directory)
        self.draw_dir(files,full_refresh=True)
        tab_num.append((0,time_us()))
        self.read_battery_v()
        while True:
#             self.mem("input cycle")
            gc.collect()
            action = self.inputs()
            if len(tab_num) > 10:
                tab_num.pop(0)
            if action == "escape":
                sleep(.2)
                self.display.fill_rectangle(0, 0, 240, 7 + 22 * min(len(files),13), color565(0, 0, 0))
                return
            elif action == "select":
                if str(files[(tab_num[-1][0])]).endswith(".xhtml"):
                    chp = 0
                    chaption = self.display_chapter(str(directory)+"/"+str(files[(tab_num[-1][0])]))
                    print(chp,len(files))
                    while chaption == "next":
                        chp +=1
                        print(chp,len(files))
                        if tab_num[-1][0]+chp < len(files):
                            self.display.draw_text(160,310,"next chapter",self.font,color565(250,200,100))
                            chaption = self.display_chapter(str(directory)+"/"+str(files[(tab_num[-1][0])+chp]))
                        else:
                            self.display.draw_text(0,310,"that was the last in dir",self.font,color565(250,200,100))
                            chaption = "done"
                            sleep(.5)
                    print(directory)
                    self.display.fill_rectangle(0, 0, 240, 320, color565(0, 0, 0))
                    self.draw_dir(files,tab_num,full_refresh=True)
                    self.read_battery_v()
                    sleep(.5)
                    
                elif str(files[(tab_num[-1][0])]).endswith("stop.txt"):
                    self.stop()
                    
                elif str(files[(tab_num[-1][0])]).endswith(".raw"):
                    path = str(directory)+"/"+str(files[(tab_num[-1][0])])
                    print(path)
                    self.disply_sdimage(path)
                    
                else:    
                    self.display.fill_rectangle(0, 0, 240, 7 + 22 * min(len(files),13), color565(0, 0, 0))
                    self.file_navigation(str(directory)+"/"+str(files[(tab_num[-1][0])]))
                    self.draw_dir(files,tab_num,full_refresh=True)
                    print("has returned",directory)
            elif action == "up":
                if tab_num[-1][0] > 0:
                    tab_num.append((tab_num[-1][0]-1,time_us()))
                    self.draw_dir(files,tab_num)
                    print(f"{(tab_num[-1][1])-(tab_num[-2][1]):,}")
            elif action == "down":
                if tab_num[-1][0] < len(files)-1:
                    tab_num.append((tab_num[-1][0]+1,time_us()))
                    self.draw_dir(files,tab_num)
                    print(f"{(tab_num[-1][1])-(tab_num[-2][1]):,}")

    def display_chapter(self,chapter_dir,invert_color=False):
        title, h1, body = self.extract_chapter_parts(chapter_dir)
#         print(title,body,chapter_dir)
        page_num = 1
        if invert_color:
            background = color565(200,200,200)
            text_color = color565(0,0,0)
        else:
            background = color565(0,0,0)
            text_color = color565(255,180,180)
        
        page_starts = []
        while True:
            page_starts = self.get_page(title, body, page_num, page_starts, txt_color=text_color, background=background)
            self.read_battery_v(310)
            action = self.inputs()
#             self.mem("chap nav")
            gc.collect()
            if action == "up" and page_num > 1:
                page_num -= 1
            elif action == "down":
                page_num += 1
                if page_num > len(page_starts)-1:
                    print("next chapter")
                    return "next"
            elif action == "escape":
                return "done"
            elif action == "select":
                print(body)
                data = [title,len(str(body).split())]
                self.chapter_options(data)
            self.display.fill_rectangle(0,0,240,320,background)
            

    def extract_chapter_parts(self, filepath):
        title = None
        h1 = None
        body_lines = []
        in_body = False
        line = None
        gc.collect()
#         self.mem("start extract chap")

        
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
                    
#                     self.mem("pre lower")
                    gc.collect()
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
#             return None, None, []
        
        print("extract chapter: returning", gc.mem_free())
        return title, h1, body_lines

    
    def build_pages(self, title, body_lines,background=0):
        page_starts = []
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

            page_starts.append(current_para)
            current_para = temp_para

        # Finally, add one last entry to mark the end
        page_starts.append(total_paragraphs)
        self.display.fill_rectangle(0,0,240,320,background)
        return page_starts

    def get_page(self, title, body_lines, page_num, page_starts, txt_color, background=0):
        print("page number:",page_num, len(page_starts))
        print(title,"----",page_starts)
        page_num = int(page_num)
        
        if background:
            wrap_offset = 1
        else:
            wrap_offset = 0

        if not page_starts:
            page_starts = self.build_pages(title, body_lines, background)

        if page_num < 1 or page_num >= len(page_starts):
            print("Invalid page number!")
            self.display.draw_text(0,312,"Invalid page number!",self.font,color565(250,0,0),background=background)
            return

        start_para = page_starts[page_num - 1]
        end_para = page_starts[page_num]

        paragraph_offset = 0

        if page_num == 1:
            num_lines = self.display.draw_wrapped_text(10, 0, title, self.font2, 0, 200, color565(100,100,255),background=background)
            paragraph_offset = 12 * num_lines + 4

        for idx in range(start_para, end_para):
            paragraph = body_lines[idx]
            num_lines = self.display.draw_wrapped_text(wrap_offset, paragraph_offset, paragraph, self.font, 0, 315, txt_color,background=background)
            paragraph_offset += 10 * num_lines + 7

        x = 240-(len(f"{page_num}/{len(page_starts)}")*6)
        self.display.draw_text(x,310,f"{page_num}/{len(page_starts)-1}",self.font,color565(255,90,90),background=background)
        return page_starts

    def mem(self, w):
        gc.collect()
        print("M***", w, gc.mem_free())
        micropython.mem_info()
    
    def read_battery_v(self,y=300):
        voltage = self.battery.read_u16()*6.6/65535
        percent = round((voltage-2.8)*1000/(4.2-2.8))
        if percent < 25:
            c = [255,100,100]
        else:
            c = [100,100,255]
        self.display.draw_text(00,y,f"{voltage:.3} {percent/10}%",self.font,color565(c[0],c[1],c[2]))
        
    def chapter_options(self,data=("None","None")):
        action = "no"
        background = color565(40,40,40)
        buttons = ["Save Place","Like Chap","Chap Jump ","Brightness","Colors","Off","Home"]
        while True:
            self.display.fill_rectangle(11,11,218,298,background)
            self.display.draw_rectangle(10,10,220,300,color565(70,70,70))
            self.display.draw_text(65,13,"Chapter info:",self.font2,color565(120,140,250),background)

            self.display.draw_text(14,29,"Chapter Title:",self.font,color565(34,208,140),background)
    #         self.display.draw_text(110,29,data[1],self.font,color565(87,150,240),background)
            title_lines = self.display.draw_wrapped_text(14,39,data[0],self.font,0,100,color565(87,150,240),background=background)
            self.display.draw_text(14,39+10*title_lines,"Chapter Word Count:",self.font,color565(34,208,140),background)
            self.display.draw_text(14,49+10*title_lines,f"{data[1]:,}",self.font,color565(87,150,240),background)
            
            position = 0
            bpass = False
            while action != "escape":
                self.draw_buttons(20,225,220,85,20,buttons[0:2],position,bpass=bpass)
                self.draw_buttons(20,250,220,85,20,buttons[2:4],position,select_offset=2,bpass=bpass)
                self.draw_buttons(20,275,220,55,20,buttons[4:7],position,select_offset=4,bpass=bpass)
                bpass=True
                action = self.inputs()
                if action == "up":
                    position -= 1
                elif action == "down":
                    position += 1
                elif action == "select":
                    if position == 5:
                        self.stop()
                    elif position == 2:
                        self.chapter_jump(background)
                        print("done or just back")
                    elif positon > 6:
                        self.displa_time()
                elif action == "escape":
                    return
                sleep(.1)

        
        

        
        
    def draw_buttons(self,x,y,xend,bwidth,bheight,labels,selected,colors=(color565(120,160,250),color565(200,255,240)),select_offset=0,bpass=True,bbox=False):
        xdelta = xend-x
        spacing = (xdelta)//len(labels)
        if bpass: 
            if not select_offset-1 <= selected <= select_offset+len(labels):
                return
        selected = selected - select_offset
        # bounding x ends
        if bbox: # boundingbox
            self.display.draw_vline(x,y,bheight,color565(255,255,255))
            self.display.draw_vline(xend,y,bheight,color565(255,0,255))
            self.display.draw_hline(x,y,xdelta,color565(0,255,255))
            self.display.draw_hline(x,y+bheight,xdelta,color565(255,255,0))
                
        for l in range(len(labels)):
            if l == selected:
                c = 0
            else:
                c = 1
            bspace = l*spacing
            xoffset = (xdelta - spacing*(len(labels)-1)-bwidth)//2

            self.display.fill_rectangle(x+1+bspace+xoffset,y,bwidth-1,bheight,colors[c])  # +l*spacing+bwidth//4
            self.display.draw_vline(x+bspace+xoffset,y+1,bheight-2,colors[c]) #  +l*spacing+bwidth//4
            self.display.draw_vline(x+bspace+xoffset+bwidth,y+1,bheight-2,colors[c]) #   +bwidth+l*spacing+bwidth//4 
            self.display.draw_text(x+bspace+xoffset-((len(labels[l])*7)//2)+(bwidth//2),y+(bheight//2)-5,labels[l],self.font2,0,background=colors[c])  #  +l*spacing-((len(labels[l])*7)//2)+(bwidth//2)
#             print(len(labels[l])//2)


    def chapter_jump(self,background):
        self.display.draw_rectangle(20,110,200,190,color565(70,70,70))
        self.display.fill_rectangle(21,111,198,188,background)
        self.display.draw_text(65,115,"Chapter Jump",self.font2,color565(120,140,250),background)
        self.draw_buttons(35,170,195,15,20,['1','2','3','4'],0)
        TODO = [2,7,10,10] # place holder var
        for i in range(4):
            var_num = TODO[3-i]
            while True:
                action = self.inputs()
                if action == "escape":
                    return
                elif action == "select":
                    action = "no"
                    selected = 0
                    while action not in ["select","escape"]:
                        sleep(.1)
                        self.display.fill_vrect(46,120,18,170,background)
                        self.display.draw_rectangle(46+i*20,170-(min(selected,4)*12),18,var_num*12+2,color565(70,70,70))
                        self.display.fill_vrect(47+i*20,171-(min(selected,4)*12),16,var_num*12,background)
                        for n in range(var_num):
                            y = 175+n*12
                            if selected <= 4 or n > selected-5:
                                self.display.draw_text(51+i*20,y-selected*12,str(n),self.font2,color565(120,140,250),background)
                        action = self.inputs()
                        print("input!",action)
                        if action == "down" and selected > 0:
                            selected -= 1
                        elif action == "up" and selected < var_num-1:
                            selected += 1
                        print(selected)
                        sleep(.3)
                sleep(.1)


    
    def display_draw_test(self):
        self.display.fill_rectangle(0,0,240,320,color565(255,255,255))
        self.display.draw_line(10,10,100,100,0)
        self.display.draw_rectangle(50,10,40,40,0)
        self.display.fill_hrect(10,10,20,20,color565(0,0,255))
        sleep(2)
        self.display.fill_rectangle(0,0,240,320,color565(255,255,255))
        self.spi2 = SPI(0, baudrate=4000, sck=Pin(18), mosi=Pin(19))
        self.display.draw_line(10,10,100,100,0)
#         self.display.fill_rectangle(50,10,40,40,0)
#         for i in range(10000):
#             self.display.draw_pixel(10+i//100,100+i%100,color565(0,0,255))
        self.spi2 = SPI(0, baudrate=400000000, sck=Pin(18), mosi=Pin(19))
        self.display.fill_rectangle(0,0,240,320,color565(255,255,255))
        
    def disply_sdimage(self,path):
        self.display.draw_image(path)
        self.inputs()

    def stop(self):
        print("death")
        os.sync()
        os.umount("/sd")
        self.display.draw_text(0,310,"safe now",self.font,color565(250,200,100))
        sleep(1)
        self.display.display_off()
        self.backlight.value(1)
        sys.exit()

# r = ili_reader()

# r.mem("pre general nav")
# r.chapter_options()
# r.display_chapter("/sd/novels/Shadow_Slave/Text/pt00/0001_1_Nightmare_Begins.xhtml",invert_color=False)

# r.display_draw_test()1
# 
# r.file_navigation("/sd/novels/Shadow_Slave/Text/pt00")
# print("death")
# os.sync()
# os.umount("/sd")
# r.display.draw_text(0,310,"safe now",r.font,color565(250,200,100))
# sleep(1)
# r.display.display_off()
# r.backlight.value(1)
# print("why are you here?")

from time import sleep
import RTC_DS3231
import time
from ili9341 import Display, color565
import ili9341
from machine import Pin, SPI, ADC, PWM  # type: ignore
from xglcd_font import XglcdFont
import machine, os, sdcard, re, gc, sys, micropython
machine.freq(200000000)
prev = time.time_ns()

def time_us():
    return time.time_ns() // 1000


class ili_reader:
    def __init__(self):
        self.spi2 = SPI(0, baudrate=400000000, sck=Pin(18), mosi=Pin(19))
        self.display = Display(self.spi2, dc=Pin(21), cs=Pin(17), rst=Pin(20),rotation=180)
        self.backlight = Pin(22,Pin.OUT)#PWM(12, 50)
        self.backlight.value(0)
        self.backlight = PWM(Pin(22))
        self.backlight.freq(1000)
        self.brightness = 80
        self.backlight.duty_u16(int(65535*(100-self.brightness)/100))
        self.font = XglcdFont('font/FixedFont5x8.c', 5, 8)
        self.font2 = XglcdFont('font/ArcadePix9x11.c', 9, 11)
        self.font3 = XglcdFont('font/Broadway17x15.c', 17, 15)
        self.font4 = XglcdFont('font/Unispace12x24.c', 12, 24)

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
        print("init time:",f"{time.time_ns()-prev:,}")
        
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

     
    def file_navigation(self,directory="/sd/novels",jumping=False):
        print(directory)
        tab_num = []
        files = self.get_cur_dir(directory)
        
        if jumping:
            while True:
                nav_action = self.chapter_jump(jumping[0],files,directory,jumping[1])
                print("nav_action",nav_action)
                if isinstance(nav_action, list) and not directory.endswith("Text"):
                    print(directory,nav_action)
                    return nav_action  ## i sure really use concintant varibales, also learn to speel*now its just a joak
                if nav_action == "done":
                    break
                else:
                    jumping = [nav_action,0]
        else:
            self.draw_dir(files,full_refresh=True)
        
        if not jumping:
#             self.draw_dir(files,full_refresh=True)
            tab_num.append((0,time_us()))
            self.read_battery_v()
            self.display_time()
        while True:
#             self.mem("input cycle")
            gc.collect()
            if jumping:
                action = "select"
                
            else:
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
                    if isinstance(chaption, list):
                        return chaption
                    print(chp,len(files))
                    while chaption == "next":
                        chp +=1
                        print(chp,len(files))
                        if tab_num[-1][0]+chp < len(files):
                            self.display.draw_text(160,310,"next chapter",self.font,color565(250,200,100))
                            chaption = self.display_chapter(str(directory)+"/"+str(files[(tab_num[-1][0])+chp]))
                            if isinstance(chaption, list):
                                return chaption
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
                    nav_action = self.file_navigation(str(directory)+"/"+str(files[(tab_num[-1][0])]))
                    if isinstance(nav_action, list) and not directory.endswith("novels"):
                        if directory.endswith("Text"):
                            print(directory,nav_action)
                            if nav_action[4] == 16:
                                nav_action = self.chapter_jump(nav_action,files,directory)
                                print("double shit",nav_action)
                            elif nav_action[4] == "home_plz":
                                return nav_action
                            else:
                                self.display.fill_vrect(0,0,240,320,0)
                        else:
                            return nav_action
                    self.display.fill_rectangle(0, 0, 240, 320, color565(0, 0, 0))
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
        print("-------==-------", title, "chap_dir", chapter_dir)
        print("LENGTH of body:", len(body))
        print("BODY sample preview:", body[:3])  # Print first few lines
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
                chap_action = self.chapter_options(data)
                if chap_action:
                    return chap_action
            self.display.fill_rectangle(0,0,240,320,background)
            

    def extract_chapter_parts(self, filepath):
        title = None
        h1 = None
        body_lines = []
        in_body = False
        line = None
        gc.collect()
        try:
            print("going to extract chapter", filepath,"\n")
            with open(filepath, 'r') as f:
                print("File size:", os.stat(filepath)[6], "bytes")
                while True:
                    #line = f.readline()
                    line = f.read()
                    if not line:
                        print("breaking, i guess not a line\n")
                        break
                    line = line.strip()
                    if not line:
                        print("next loop, i don't even know now\n")
                        continue  # skip empty lines
                    sleep(0.00001)
                    
#                     self.mem("pre lower")
                    gc.collect()
                    line_lower = line.lower()

                    if not title and "<title>" in line_lower:
                        print("title making\n")
                        start = line_lower.find("<title>") + 7
                        end = line_lower.find("</title>")
                        title = line[start:end]

                    if "<body" in line_lower:
                        in_body = True

                    if in_body:
                        print("in body---------------------",line_lower,"\n")
                        for tag in ["h1", "h2", "h3"]:
                            if not h1 and f"<{tag}>" in line_lower:
                                start = line_lower.find(f"<{tag}>") + len(tag) + 2
                                end = line_lower.find(f"</{tag}>")
                                h1 = line_lower[start:end]
                                break
                        pos = 0
                        while True:
                            p_start = line_lower.find("<p", pos)
                            if p_start == -1:
                                break
                            p_start_end = line_lower.find(">", p_start)
                            if p_start_end == -1:
                                break
                            p_end = line_lower.find("</p>", p_start_end)
                            if p_end == -1:
                                break
                            # Extract from original line using same positions
                            paragraph = line[p_start_end + 1 : p_end].strip()
                            if paragraph:
                                body_lines.append(paragraph)
                            pos = p_end + 4

                    

                    if "</body>" in line_lower:
                        print("extract chapter: breaking!",line_lower,"\n")
                        break

        except Exception as e:
            print("oops sd prob:", e)
            sys.print_exception(e)
            self.display.draw_text(0,310,"oops sd prob",self.font,color565(255,0,0))
            self.directory = self.directory[:self.directory.rfind("/")]
#             return None, None, []
        
        print("extract chapter: returning", gc.mem_free())
        print("body_lines+-+-+-+-+-:",body_lines)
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
                print(paragraph, "paragraph")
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
            self.display_time(14,59+10*title_lines,background)
            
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
                        chap_action = self.chapter_jump_selecter(background)
                        if chap_action:
                            return chap_action
                        else:
                            self.display.fill_rectangle(20,100,200,200,background)
                        print("done or just back")
                        bpass=False 
                    elif position == 3:
                        self.display_brightness(background)
                        self.display.fill_rectangle(20,100,200,200,background)
                        bpass = False
                    elif position == 6:
                        chap_action = self.home_jump()
                        return chap_action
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


    def chapter_jump_selecter(self,background):
        self.display.draw_rectangle(20,100,200,200,color565(70,70,70))
        self.display.fill_rectangle(21,101,198,198,background)
        self.display.draw_text(65,105,"Chapter Jump",self.font2,color565(120,140,250),background)
        self.display.draw_text(180,280,"Done",self.font2,color565(120,40,200),background)
        TODO = [2,3,7,4,0X10] # place holder var from currentoy avaiable num chaperts, last one is key for leaving
        land_point = list(TODO)
        cur_digi = 0
        for l in range(4):
            if l == cur_digi:
                lc = 250
            else:
                lc = 40
            self.display.draw_text(48+l*40,170,str(land_point[l]),self.font4,color565(170,lc,200),background)
        while True:
            var_num = TODO[cur_digi]+1
            action = self.inputs()
            if action == "escape":
                return None
            elif action == "select":
                action = "no"
                if cur_digi == 4:
                    print("jump to:",land_point)
                    return land_point
                selected = land_point[cur_digi]
                sleep(.4)
                var_num = TODO[cur_digi]+1
                if TODO[0] > land_point[0] and cur_digi > 0:
                    var_num = 10
                while action not in ["select","escape"]: ########### maybe make function later
                    action = None
                    self.display.fill_vrect(46+cur_digi*40,122,18,173,background)
                    self.display.draw_rectangle(46+cur_digi*40,172-(min(selected,4)*12),18,min(var_num,var_num+4-selected)*12+3,color565(70,70,70))
                    self.display.fill_vrect(47+cur_digi*40,173-(min(selected,4)*12),16,min(var_num,var_num+4-selected)*12,background+100)
                    for n in range(var_num):
                        y = 175+n*12
                        if selected <= 4 or n > selected-5:
                            if n == selected:
                                s = 100
                            else:
                                s = 0
                            self.display.draw_text(51+cur_digi*40,y-selected*12,str(n),self.font2,color565(120+s,140+s,250),background)
                    while not action:
                        action = self.inputs()
                        if action == "down" and selected > 0:
                            selected -= 1
                        elif action == "up" and selected < var_num-1:
                            selected += 1
                        elif action == "select":
                            land_point[cur_digi] = selected
                        elif action != "escape":
                            action = None
                            sleep(.1)
                            
                    sleep(.1)
                print("returned")
                self.display.fill_rectangle(46+cur_digi*40,122,18,173,background)
            elif action == "down":
                cur_digi = min(cur_digi+1,4)
            elif action == "up":
                cur_digi = max(cur_digi-1,0)
            
            if land_point[0] >= TODO[0]: # fix over shoots
                if land_point[1] > TODO[1]:
                    land_point[1] = TODO[1]
                if land_point[2] > TODO[2]:
                    land_point[2] = TODO[2]
                if land_point[3] > TODO[3]:
                    land_point = TODO[3]
                print(land_point)
            for l in range(4): # num redisplay
                if l == cur_digi:
                    lc = 250
                else:
                    lc = 40
                self.display.draw_text(48+l*40,170,str(land_point[l]),self.font4,color565(170,lc,200),background)
            if cur_digi == 4:
                self.display.draw_text(180,280,"Done",self.font2,color565(120,250,200),background)
            else:
                self.display.draw_text(180,280,"Done",self.font2,color565(120,40,200),background)
            sleep(.1)

    def chapter_jump(self,chapter,dir_items,directory,cycle_num=0):
        print("nothing here to see ;)")
        if cycle_num == 0:
            hundred_chap = int(f"{chapter[0]}{chapter[1]}")
            for tab_num in range(len(dir_items)):
                if dir_items[tab_num].endswith(str(hundred_chap)):
                    print("hundrenth",hundred_chap)
                    break
        elif cycle_num == 1:
            tab_num = int(str(chapter[2])+str(chapter[3]))
            chap_action = self.display_chapter(directory+"/"+dir_items[tab_num])
            return chap_action
        cycle_num = [chapter,cycle_num+1]
        chap_action = self.file_navigation(directory+"/"+dir_items[tab_num],cycle_num)
        return chap_action

    def display_brightness(self,background):
        next_bright = self.brightness
        self.display.draw_rectangle(20,100,200,200,color565(70,70,70))
        self.display.fill_rectangle(21,101,198,198,background)
        self.display.draw_text(80,105,"Brightness",self.font2,color565(120,140,250),background)
        self.display.draw_rectangle(40,160,160,40,color565(70,70,70))
        self.display.fill_rectangle(42,162,int(next_bright*156/100),36,color565(250,250,int(next_bright*2.55)))
        self.display.draw_text(100,140,f"{next_bright}%",self.font2,color565(120,140,250),background)
        sleep(.5)
        while True:
            action = self.inputs()
            print(action)
            if action == "escape":
                return
            elif action == "select":
                self.brightness = next_bright
                return
            elif action == "up" and next_bright<100:
                self.display.fill_rectangle(42+int(next_bright*156/100),162,2,36,color565(250,250,int(next_bright*2.55)))
                next_bright += 1
                self.display.draw_text(100,140,f"{next_bright}%",self.font2,color565(120,140,250),background)
            elif action == "down" and next_bright>1:
                self.display.fill_rectangle(41+int(next_bright*156/100),162,2,36,background)
                next_bright -= 1
                self.display.fill_rectangle(100,140,36,12,background)
                self.display.draw_text(100,140,f"{next_bright}%",self.font2,color565(120,140,250),background)
            self.backlight.duty_u16(int(65535*(100-next_bright)/100))
                
    def home_jump(self):
        return [0,0,0,0,"home_plz"]
    
    def novel_options(self,novel):
        print("nothing")
        
    def display_time(self,x=110,y=310,background=0):
        r = self.rtc.DS3231_ReadTime()
        self.display.draw_text(x,y,f"{r[2]}:{r[1]} {r[3]} {r[4]},{r[6]}",self.font,color565(180,210,255),background)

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
        os.sync()
        os.umount("/sd")
        self.display.draw_text(0,310,"safe now",self.font,color565(250,200,100))
        sleep(1)
        self.display.display_off()
        self.backlight.duty_u16(65535)
        sys.exit()
        print("death")
        
    def pixel_flash(self):
        for i in range(125):
            r = (i*51)%256
            g = (((i*51)//255)*51)%256
            b = (((((i*51)//255)*51)//255)*51)%256
            print(r,g,b)
            self.display.fill_rectangle(0,0,240,320,color565(r,g,b))
            
    def xhtml_test(self,filepath):
        i = 0
        with open(filepath, 'r') as f:
            text = f.readlines()
            print(text)
            print(i)
            i += 1

if __name__ == "__main__":
    r = ili_reader()
    r.file_navigation()
# text = r.extract_chapter_parts(input("input filepath:"))
# print(text)
#     /sd/novels/z_alsiain/Text/0001__prologue_.xhtml  /sd/novels/Shadow_Slave/Text/pt00/0001_1_Nightmare_Begins.xhtml'  /sd/novels/Omniscient Reader's Viewpoint/Text/pt00/chap_00001.xhtml

# r.display_brightness(0)
# r.mem("pre general nav")

# try:
#     r.chapter_options()
# finally:
#     r.display.display_off()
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




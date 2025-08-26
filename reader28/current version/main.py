# import novel_reader_240x320
# import novel_reader_240x320_32625
print("start of main, importing ...")
from machine import Pin
from time import sleep
import os
from novel_reader_2432_rev4_1 import ili_reader
from ili9341 import Display, color565
print("imports done...")
alt = Pin(2, Pin.IN, Pin.PULL_UP)

print(alt.value(),"alt")
print("hello world")
i = ili_reader()
print("class assignment to 'i'")
try:
    if alt.value() == 0:
        i.chapter_options()
    else:
        i.file_navigation()#"/sd/novels/Shadow_Slave/Text/pt00")
        print("death")
        os.sync()
        os.umount("/sd")
        i.display.draw_text(0,310,"safe now",r.font,color565(250,200,100))
        sleep(1)
        i.display.display_off()
        i.backlight.value(1)
        print("why are you here?")
except Exception as e:
    i.display.fill_rectangle(0,0,240,320,0)
    i.display.draw_text(10,10,"Uh Oh, shit gone wrong buddy",i.font2,color565(255,100,0))
    i.display.draw_wrapped_text(10,30,str(e),i.font2,0,310,color565(255,100,0))
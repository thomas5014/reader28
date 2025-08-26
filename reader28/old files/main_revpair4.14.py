# import novel_reader_240x320
# import novel_reader_240x320_32625
from machine import Pin
from time import sleep
import os
from novel_reader_2432_rev4_1 import ili_reader

alt = Pin(2, Pin.IN, Pin.PULL_UP)


if alt.value() == 0:
    i = ili_reader()
    i.chapter_options()
else:
    i = ili_reader()
    i.file_navigation()#"/sd/novels/Shadow_Slave/Text/pt00")
    print("death")
    os.sync()
    os.umount("/sd")
    i.display.draw_text(0,310,"safe now",r.font,color565(250,200,100))
    sleep(1)
    i.display.display_off()
    i.backlight.value(1)
    print("why are you here?")

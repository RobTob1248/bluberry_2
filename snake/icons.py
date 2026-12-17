from framebuf import FrameBuffer, RGB565
from main_radio_class import color
from array import array

def rotate_90_cw(src_buf):
    dst_bytes = bytearray(len(memoryview(src_buf)))
    dst_buf = FrameBuffer(dst_bytes, 16, 16, RGB565)
    
    for y in range(16):
        for x in range(16):
            c = src_buf.pixel(x, y)
            if c:
                dst_buf.pixel(15 - y, x, c)
                
    return dst_buf

body = FrameBuffer(bytearray(16*16*2), 16, 16, RGB565)
body.fill(color(0, 0, 255))



head_from_left = FrameBuffer(bytearray(16*16*2), 16, 16, RGB565)
head_from_left.fill(color(0, 0, 255))

head_from_left.fill_rect(3, 3, 2, 4, color(255, 255, 255))
head_from_left.fill_rect(4, 4, 1, 2, color(0, 0, 0))

head_from_left.fill_rect(3, 9, 2, 4, color(255, 255, 255))
head_from_left.fill_rect(4, 10, 1, 2, color(0, 0, 0))

head_from_left.fill_rect(12, 4, 1, 2, color(0, 0, 200))
head_from_left.fill_rect(12, 10, 1, 2, color(0, 0, 200))

head_from_up = rotate_90_cw(head_from_left)


head_from_right = rotate_90_cw(head_from_up)


head_from_down = rotate_90_cw(head_from_right)

def apple(x, y):
    if (x + y) % 2 == 0:
        back = color(100, 255, 100)
    else:
        back = color(0, 255, 0)
    
    fb = FrameBuffer(bytearray(16*16*2), 16, 16, RGB565)
    fb.fill(back)
    octogon = array('h', [3, 0, 6, 0, 9, 3, 9, 6, 6, 9, 3, 9, 0, 6, 0, 3])
    fb.poly(3, 4, octogon, color(255, 0, 0), True)
    fb.pixel(7, 3, color(150, 75, 0))
    fb.pixel(7, 2, color(150, 75, 0))
    fb.rect(8, 1, 3, 2, color(50, 200, 50))
    fb.pixel(11, 1, color(50, 200, 50))
    
    return fb


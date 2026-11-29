"""Paint the original signs as an atlas. Requires Pillow; its bundled typeface is sufficient."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

NAMES=(('ISLAND LINEN','COTTON GOODS','COASTAL WEAR','LINEN & COTTON','ISLAND OUTFITTERS'),
       ('POTTERY','HANDMADE CLAY','CLAY STUDIO','CERAMICS','STONEWARE'),
       ('STRAW HATS','HAT SHOP','PALM & STRAW','SUN HATS','WOVEN GOODS'))
DESCRIPTIONS=('C L O T H I N G','C E R A M I C   W O R K S','M I L L I N E R Y')
PAIRS=(('#214b4a','#e5d7a6'),('#e1d5b5','#3c5148'),('#853e36','#f5deb7'),
       ('#273e51','#eddeab'),('#d4cabe','#593f34'))


def icon(draw,kind,ink):
    if kind==0:
        draw.line([(80,81),(80,76),(92,68),(91,57),(83,53),(76,57)],fill=ink,width=4)
        draw.line([(80,81),(37,107),(39,112),(120,112),(123,107),(80,81)],fill=ink,width=4)
    elif kind==1:
        draw.polygon([(63,52),(98,52),(93,63),(93,72),(108,83),(105,101),
                      (93,113),(70,113),(58,101),(54,84),(67,72),(67,63)],fill=ink)
    else:
        draw.arc((37,93,125,115),0,360,fill=ink,width=4)
        draw.line([(52,102),(63,66),(75,61),(82,68),(90,62),(99,67),(109,103)],fill=ink,width=4)
        draw.line([(57,91),(104,91)],fill=ink,width=5)


def lettering(draw,at,word,limit,size,ink):
    while size>10:
        font=ImageFont.load_default(size=size)
        if draw.textlength(word,font=font)<=limit: break
        size-=1
    draw.text(at,word,anchor='mm',font=font,fill=ink,stroke_width=int(size>=35),stroke_fill=ink)


def build():
    atlas=Image.new('RGB',(2048,2048))
    for i in range(15):
        variant,kind=divmod(i,3)
        bg,ink=PAIRS[(variant+kind)%len(PAIRS)]
        sign=Image.new('RGB',(768,192),bg)
        pen=ImageDraw.Draw(sign)
        style=(variant+kind)%3
        if style==0:
            pen.rounded_rectangle((10,10,757,181),radius=12,outline=ink,width=3)
            pen.line([(139,43),(139,149)],fill=ink,width=2)
            icon(pen,kind,ink)
            lettering(pen,(443,83),NAMES[kind][variant],555,62,ink)
            lettering(pen,(443,135),DESCRIPTIONS[kind],478,22,ink)
        elif style==1:
            for y in (15,176):
                pen.line([(35,y),(732,y)],fill=ink,width=3)
                pen.line([(73,y+(-5 if y>100 else 5)),(694,y+(-5 if y>100 else 5))],fill=ink)
            lettering(pen,(384,88),NAMES[kind][variant],664,75,ink)
            lettering(pen,(384,141),DESCRIPTIONS[kind],545,19,ink)
        else:
            pen.rectangle((9,9,758,182),outline=ink,width=3)
            pen.ellipse((27,41,135,149),fill=ink)
            icon(pen,kind,bg)
            lettering(pen,(444,65),DESCRIPTIONS[kind],530,20,ink)
            lettering(pen,(444,117),NAMES[kind][variant],552,63,ink)
        for x in (23,745):
            for y in (23,169): pen.ellipse((x-2,y-2,x+2,y+2),fill=ink)
        atlas.paste(sign.resize((1024,256),Image.Resampling.LANCZOS),((i%2)*1024,(i//2)*256))
    atlas.save(Path(__file__).with_name('PaintedSigns.png'),optimize=True)


if __name__=='__main__':
    build()

"""Original printed markings for the fictional Sandpiper 27, including its local chart."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZE = 1024
# Pillow coordinates, with a gutter around each rectangle for mipmaps.
REGIONS = {'registration':(8,8,732,174),'fleet':(8,184,720,272),'crest':(745,8,1016,280),
           'chart':(10,297,603,689),'radio':(620,300,1012,505),'placard':(620,522,1010,688),
           'switches':(10,710,1008,824),'wing':(10,845,1008,1010)}


def make(output):
    from PIL import Image, ImageDraw, ImageFont

    fonts = [Path('C:/Windows/Fonts/arialbd.ttf'),Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
             Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]
    path = next(p for p in fonts if p.exists())
    font = lambda px: ImageFont.truetype(str(path),px)
    atlas = Image.new('RGBA',(SIZE,SIZE))
    navy,cream,teal = '#19364b','#e5e1d1','#398f91'

    def patch(name,base=None):
        l,t,r,b = REGIONS[name]
        im = Image.new('RGBA',(r-l,b-t),base or (0,0,0,0))
        return im,ImageDraw.Draw(im)

    def place(name,im):
        atlas.paste(im,REGIONS[name][:2])

    for name,word,px,ink in [('registration','KX–27',149,navy),('fleet','SANDPIPER   /   AIR SERVICE',41,navy),
                             ('wing','KX–27',144,cream)]:
        im,d = patch(name)
        d.text((im.width/2,im.height/2),word,anchor='mm',fill=ink,font=font(px))
        place(name,im)
    im,d = patch('crest')
    d.ellipse((20,20,247,247),fill=navy,outline=cream,width=9)
    d.ellipse((33,33,234,234),outline=teal,width=4)
    # In-flight seabird above two wave lines; original vector-like badge.
    d.polygon([(48,116),(109,129),(151,95),(185,90),(154,108),(137,137),(120,152),(98,145)],fill=cream)
    d.line([(64,166),(101,163),(129,174),(158,173),(201,158)],fill=teal,width=7)
    d.text((134,198),'CAY 27',font=font(21),fill=cream,anchor='mm')
    place('crest',im)

    im,d = patch('chart','#193944')
    # Fixed area chart. Its land follows the same source map as the actual flight.
    scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
    xmin,xmax,ymin,ymax=-4400.,5100.,-3100.,3300.
    def chart(p):
        north,east=p[:2]
        return ((east-xmin)/(xmax-xmin)*im.width,(ymax-north)/(ymax-ymin)*im.height)
    for x in range(0,im.width,50): d.line((x,0,x,im.height),fill='#20434b')
    for y in range(0,im.height,50): d.line((0,y,im.width,y),fill='#20434b')
    for shape in scene['land_polygons']:
        d.polygon([chart(p) for p in shape['outer']],fill='#7a8874',outline='#bacbad',width=2)
        for hole in shape['holes']:
            d.polygon([chart(p) for p in hole],fill='#193944')
    d.rectangle((0,0,im.width,37),fill='#15272a')
    d.text((10,6),'NAV   /   KEY WEST',fill='#d7dfcc',font=font(20))
    d.text((im.width-10,6),'N UP',anchor='ra',fill='#a2cbb7',font=font(19))
    d.text((im.width*.49,im.height*.52),'KEY WEST',anchor='mm',fill='#253a36',font=font(20))
    d.text((12,im.height-24),'AREA CHART',fill='#c9d6c8',font=font(15))
    place('chart',im)
    im,d = patch('radio','#19201f')
    d.text((16,11),'COM   /   STANDBY',font=font(24),fill='#aaa99a')
    d.rounded_rectangle((14,52,im.width-15,159),radius=6,fill='#0e211f',outline='#526158',width=3)
    d.text((im.width/2,103),'122.800',anchor='mm',font=font(76),fill='#a1c192')
    d.text((19,171),'VOL                      MHz',font=font(17),fill='#d1ccbc')
    place('radio',im)
    im,d = patch('placard','#313c3c')
    d.rectangle((3,3,im.width-4,im.height-4),outline='#9a9c8c',width=3)
    d.text((15,13),'SANDPIPER  /  27',font=font(32),fill=cream)
    d.line((14,58,im.width-15,58),fill=teal,width=5)
    d.text((15,75),'NORMAL CATEGORY',font=font(22),fill='#c4c2b1')
    d.text((15,113),'AIRFRAME   0027',font=font(19),fill='#c4c2b1')
    place('placard',im)
    im,d = patch('switches','#39413f')
    for i,word in enumerate(['MASTER','AVIONICS','NAV','STROBE','PITOT','CABIN']):
        d.text(((i+.5)*im.width/6,im.height/2),word,anchor='mm',font=font(26),fill=cream)
    place('switches',im)
    output.parent.mkdir(parents=True,exist_ok=True)
    atlas.save(output)


if __name__=='__main__':
    make(ROOT/'Art/OldTownAircraft/Markings.png')

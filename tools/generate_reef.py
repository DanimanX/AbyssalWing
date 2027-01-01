"""Draw four-frame pixel sprites for the reef formations and the citadel boss."""
from pathlib import Path
from math import sin, cos, pi
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "assets/sprites"
ink, steel, silver, white = "#100e28", "#443967", "#96b3d8", "#fff6db"
gold, hot, cyan = "#ffc747", "#ff3655", "#43ffea"


def frame(kind, n):
    boss = kind == "urchin"
    w, h = (140, 86) if boss else (36, 32)
    im = Image.new("RGBA", (w,h))
    d = ImageDraw.Draw(im)
    beat = (0,1,0,-1)[n]

    def plate(points, color, edge=silver):
        d.polygon(points, color, ink)
        d.line(points[:2], edge)

    def lens(x,y,r,color):
        for k,c in enumerate((ink,steel,color)):
            a = r-k
            d.ellipse((x-a,y-a,x+a,y+a),c)
        d.point((x-1,y-1),white)

    if kind == "marlin":
        for side in (-1,1):
            y = 16+side*(10+beat*2)
            plate([(12,16),(24,y),(22,16)],"#3775ac",cyan)
            plate([(23,16),(34,y),(31,16)],steel)
        plate([(0,16),(15,11),(27,14),(29,17),(14,21)],"#168fae")
        d.line((3,16,25,16),cyan)
        lens(14,15,4,hot)
    elif kind == "crab":
        for side in (-1,1):
            for j in range(3):
                y = 16+side*(12+(j%2)*beat)
                d.line([(19+j*4,16),(24+j*4,y),(21+j*4,y)],silver,2)
            y = 16+side*(9+beat)
            plate([(2,y),(13,y-4),(21,16),(15,y+5),(4,y+4),(11,y)],"#ec4544",gold)
        plate([(10,13),(23,8),(30,15),(25,23),(12,21)],"#c23459",gold)
        lens(16,15,5,cyan)
    elif kind == "squid":
        for j in range(5):
            points = [(x,16+(j-2)*3+round(2*sin(x*.46+j+n*pi/2))) for x in range(2,19)]
            d.line(points,ink,3)
            d.line(points,cyan if j%2 else "#ed79ff")
        plate([(12,11),(22,7-beat),(34,16),(21,25+beat),(12,21)],"#8b48c0")
        for x in (21,25,29):
            d.line((x,13,x-2,19),white)
        lens(16,16,5,gold)
    elif kind == "ray":
        for side in (-1,1):
            y = 16+side*(13+beat*2)
            plate([(4,16),(23,y),(20,16),(31,16+side*4)],"#4fba73",cyan)
            d.line((13,16,21,y),gold)
        plate([(3,16),(15,11),(33,16),(14,21)],steel)
        lens(12,16,4,hot)
    else:
        for j in range(18):
            angle = (j+n/4)*pi/9
            def point(a,r):
                return (70+round(r*cos(a)),43+round(.64*r*sin(a)))
            plate([point(angle-.17,34),point(angle,65),point(angle+.17,34)],"#8f385e",gold)
            d.line((point(angle,45),point(angle,56)),hot,2)
        for r,c in [(49,ink),(47,silver),(44,steel),(39,ink),(34,"#742d65")]:
            d.ellipse((70-r,43-int(r*.64),70+r,43+int(r*.64)),c)
        for j in range(12):
            a = (j-n/4)*pi/6
            x,y = point(a,40)
            lens(x,y,5,cyan if j%3 else hot)
        for x in (74,82,90):
            d.line((x,31,x+7,50),gold,3)
        lens(51,43,17+beat,hot)
        lens(47,43,10,gold)
        d.ellipse((43,37,47,49),ink)
        d.point((45,39),white)
    return im


if __name__ == "__main__":
    for kind in ("marlin","crab","squid","ray","urchin"):
        w,h = frame(kind,0).size
        sheet = Image.new("RGBA",(4*w,h))
        for n in range(4):
            sheet.paste(frame(kind,n),(n*w,0))
        sheet.save(OUT / ("boss_urchin_3d.png" if kind=="urchin" else f"enemy_{kind}_sheet.png"))

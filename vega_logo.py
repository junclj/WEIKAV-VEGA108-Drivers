"""Generate the VEGA Studio keycap mark and Windows application icons."""
from pathlib import Path
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent / "assets"
ICON = ASSETS / "vega.ico"
SIZES = (16, 20, 24, 28, 32, 40, 48, 64, 96, 128, 256)

def generate():
    ASSETS.mkdir(exist_ok=True)
    scale = 8
    image = Image.new("RGBA", (256 * scale, 256 * scale))
    pen = ImageDraw.Draw(image)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="512" height="512">',
           '<title>VEGA Studio</title>']

    def rect(x,y,w,h,r,color):
        pen.rounded_rectangle((x*scale,y*scale,(x+w)*scale-1,(y+h)*scale-1),r*scale,color)
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')

    def poly(points,color):
        pen.polygon([(x*scale,y*scale) for x,y in points],fill=color)
        coords=" ".join(f"{x},{y}" for x,y in points)
        svg.append(f'<polygon points="{coords}" fill="{color}"/>')

    rect(4,4,248,248,57,"#10151B")
    rect(10,10,236,236,51,"#46533E")
    rect(10,10,236,222,51,"#59616B")
    rect(14,14,228,214,47,"#192028")
    poly([(34,62),(85,62),(128,154),(171,62),(222,62),(153,201),(103,201)],"#BAF57B")
    poly([(128,32),(137,59),(161,69),(137,79),(128,106),(119,79),(95,69),(119,59)],"#F3FFE6")
    svg.append("</svg>")
    (ASSETS/"vega.svg").write_text("\n".join(svg)+"\n",encoding="utf8")
    image.resize((512,512),Image.Resampling.LANCZOS).save(ASSETS/"vega.png")
    image.save(ICON,sizes=[(n,n) for n in SIZES])

def logo(size):
    with Image.open(ICON) as icon:
        return icon.ico.getimage((size,size)).convert("RGBA")

if __name__=="__main__":
    generate()

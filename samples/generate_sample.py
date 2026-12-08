from pathlib import Path
from PIL import Image, ImageDraw


def main():
    folder = Path(__file__).resolve().parent / 'bouncing_blob'
    folder.mkdir(exist_ok=True)
    heights = [0, -10, -18, -22, -18, -10, 0, 3]
    for index, offset in enumerate(heights):
        # Unequal source canvases also demonstrate the packer's centering.
        width = 80 if index % 2 == 0 else 96
        image = Image.new('RGBA', (width, 96))
        draw = ImageDraw.Draw(image)
        cx = width // 2
        draw.ellipse((cx-23, 80, cx+23, 86), fill=(22, 37, 56, 55))
        y = 53 + offset
        halfwidth = 25 if index == 7 else 21
        halfheight = 17 if index == 7 else 23
        draw.ellipse((cx-halfwidth, y-halfheight, cx+halfwidth, y+halfheight), fill='#26b795', outline='#126954', width=2)
        draw.ellipse((cx-12, y-12, cx-5, y-5), fill='#a4ffe1')
        draw.rectangle((cx-9, y-1, cx-6, y+5), fill='#172538')
        draw.rectangle((cx+6, y-1, cx+9, y+5), fill='#172538')
        draw.arc((cx-5, y+4, cx+5, y+12), 0, 180, fill='#172538', width=2)
        image.save(folder / f'frame_{index+1:02d}.png')


if __name__ == '__main__':
    main()

import os
import requests
import qrcode
import sys
import argparse
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from dotenv import load_dotenv
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader

load_dotenv()

API_KEY = os.getenv("REBRICKABLE_API_KEY")
BASE_URL = "https://rebrickable.com/api/v3/lego"
# Define path to font
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_REG = os.path.join(BASE_DIR, "assets", "fonts", "Roboto-Condensed.ttf")
FONT_BOLD = os.path.join(BASE_DIR, "assets", "fonts", "Roboto-BoldCondensed.ttf")
LOGO_PATH = os.path.join(BASE_DIR, "assets", "img", "lego-logo.png")

def fetch_json(url):
    headers = {"Authorization": f"key {API_KEY}"}
    r = requests.get(url, headers=headers)
    r.raise_for_status()
    return r.json()

def get_wrapped_text(text, font, max_width):
    """Splits a string into multiple lines to fit a specific width."""
    lines = []
    words = text.split()
    
    while words:
        line = ''
        while words and ImageDraw.Draw(Image.new('RGB', (0, 0))).textbbox((0, 0), line + words[0], font=font)[2] <= max_width:
            line += (words.pop(0) + ' ')
        lines.append(line.strip())
        
    return lines

def get_set_details(set_num):
    if "-" not in set_num: set_num = f"{set_num}-1"
    
    set_data = fetch_json(f"{BASE_URL}/sets/{set_num}/")
    
    # Minifig Count
    fig_data = fetch_json(f"{BASE_URL}/sets/{set_num}/minifigs/")
    minifig_count = sum(item['quantity'] for item in fig_data['results'])
    
    # Theme Data
    theme_data = fetch_json(f"{BASE_URL}/themes/{set_data['theme_id']}/")
    
    return {
        "num": set_num.split('-')[0],
        "name": set_data['name'],
        "year": set_data['year'],
        "parts": set_data['num_parts'],
        "figs": minifig_count,
        "theme": theme_data['name'],
        "img_url": set_data['set_img_url']
    }

def create_label_image(details):
    img = Image.new('RGB', (1200, 900), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # 1. Logo
    try:
        logo = Image.open(LOGO_PATH).convert("RGBA")
        logo.thumbnail((150, 150), Image.Resampling.LANCZOS)
        img.paste(logo, (30, 60), logo)
    except Exception as e:
        print(f"Logo error: {e}")

    # 2. Font Loading
    try:
        f_num = ImageFont.truetype(FONT_REG, 60)
        f_name_bold = ImageFont.truetype(FONT_BOLD, 80)
        f_spec_reg = ImageFont.truetype(FONT_REG, 48)
        f_spec_bold = ImageFont.truetype(FONT_BOLD, 48)
    except:
        f_num = f_name_bold = f_spec_reg = f_spec_bold = ImageFont.load_default()

    # 3. Header
    draw.text((210, 60), details['num'], (0, 0, 0), font=f_num)
    
    # Draw the Year under the Logo
    # The logo is 150px tall starting at Y=60, so it ends at Y=210.
    # We'll place the year at Y=220 to give it a little breathing room.
    year_text = str(details['year'])
    year_w = draw.textbbox((0, 0), year_text, font=f_spec_reg)[2]

    # Center it relative to the logo (Logo is 150px wide, centered at X=30 + 75 = 105)
    # Year X = (Logo Center) - (Year Half-Width)
    year_x = (30 + 75) - (year_w // 2)
    draw.text((year_x, 215), year_text, (50, 50, 50), font=f_spec_reg)
    
    # Wrapped Bold Name
    wrapped_name = get_wrapped_text(details['name'], f_name_bold, 950)
    current_y = 120
    for line in wrapped_name:
        draw.text((210, current_y), line, (0, 0, 0), font=f_name_bold)
        current_y += 65

    # 4. Divider Logic with "Year Floor"
    # The logo/year area ends around 250px. 
    # We add a 20px buffer to ensure the line never strikes the year text.
    MIN_DIVIDER_Y = 270 
    divider_y = max(MIN_DIVIDER_Y, current_y + 30)

    draw.line([(30, divider_y), (1170, divider_y)], fill=(200, 200, 200), width=2)
    
    # 5. Specifications (Bold numbers, Regular text)
    spec_y = divider_y + 25
    
    # Pieces Column
    draw.text((80, spec_y), str(details['parts']), (0, 0, 0), font=f_spec_bold)
    num_w = draw.textbbox((0, 0), str(details['parts']), font=f_spec_bold)[2]
    draw.text((80 + num_w + 12, spec_y), "Pieces", (0, 0, 0), font=f_spec_reg)

    # Vertical Divider
    draw.line([(600, spec_y - 10), (600, spec_y + 50)], fill=(200, 200, 200), width=2)

    # Minifigs Column
    draw.text((650, spec_y), str(details['figs']), (0, 0, 0), font=f_spec_bold)
    fig_w = draw.textbbox((0, 0), str(details['figs']), font=f_spec_bold)[2]
    draw.text((650 + fig_w + 12, spec_y), "Minifigures", (0, 0, 0), font=f_spec_reg)

    # 6. Box Art
    res = requests.get(details['img_url'])
    set_box = Image.open(BytesIO(res.content)).convert("RGBA")
    # Dynamic height adjustment for box art based on header expansion
    available_height = 850 - (spec_y + 60)
    set_box.thumbnail((1000, available_height), Image.Resampling.LANCZOS)
    
    box_x = (1200 - set_box.width) // 2
    img.paste(set_box, (box_x, spec_y + 80), set_box)

    # 7. Theme Brand Logo (Top Right)
    theme_name = details['theme']
    theme_filename = f"{theme_name}.png"
    theme_path = os.path.join(BASE_DIR, "assets", "img", "themes", theme_filename)

    if os.path.exists(theme_path):
        try:
            t_logo = Image.open(theme_path).convert("RGBA")
            t_logo.thumbnail((250, 120), Image.Resampling.LANCZOS)
            
            t_x = 1170 - t_logo.width
            img.paste(t_logo, (t_x, 60), t_logo)
        except Exception as e:
            print(f"Error rendering theme logo {theme_filename}: {e}")
    else:
        # LOGGING MISSING THEMES:
        # This tells you exactly what to name your next image file
        print(f"MISSING THEME LOGO: No file found at '{theme_path}'. "
              f"Please add '{theme_name}.png' to assets/img/themes/ to include this brand.")

    return img

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('sets', nargs='*')
    parser.add_argument('--file', type=str)
    args = parser.parse_args()

    set_list = args.sets
    if args.file:
        with open(args.file, 'r') as f:
            set_list.extend([line.strip() for line in f if line.strip()])

    if not set_list:
        print("No set numbers provided.")
        return

    c = canvas.Canvas("labels_output.pdf", pagesize=(4*inch, 6*inch))
    
    # 2-Label Positioning Logic
    for index, s in enumerate(set_list):
        print(f"Processing {s}...")
        try:
            details = get_set_details(s)
            pil_img = create_label_image(details)
            
            buf = BytesIO()
            pil_img.save(buf, format='PNG')
            buf.seek(0)
            
            # Determine if Top (y=3) or Bottom (y=0)
            is_top = (index % 2 == 0)
            y_pos = 3*inch if is_top else 0*inch
            
            c.drawImage(ImageReader(buf), 0, y_pos, width=4*inch, height=3*inch)
            
            # ShowPage (eject sheet) only after the bottom label is drawn
            # OR if it's the very last set in the list
            if not is_top or s == set_list[-1]:
                c.showPage()
                
        except Exception as e:
            print(f"Error on {s}: {e}")
            
    c.save()
    print("PDF Created: labels_output.pdf")

if __name__ == "__main__":
    main()

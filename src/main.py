import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
from PIL import Image, ImageDraw, ImageFont
import uuid
import hashlib
import datetime
import sys

# ===============================
# RESOURCE PATH (FOR EXE BUILD)
# ===============================

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ===============================
# LICENCE SYSTEM
# ===============================

SECRET_KEY = "DURGESHCHHAPUNIYA1980"

APP_DATA_FOLDER = r"C:\ProgramData\CalendarMaker"
LICENCE_FILE = os.path.join(APP_DATA_FOLDER, "licence.key")
RUNTIME_FILE = os.path.join(APP_DATA_FOLDER, "runtime.dat")

def get_machine_id():
    return str(uuid.getnode())

def generate_hash(data):
    return hashlib.sha256((data + SECRET_KEY).encode()).hexdigest()

def verify_licence():
    machine_id = get_machine_id()
    today = datetime.date.today()

    if not os.path.exists(LICENCE_FILE):
        return False, f"""
Licence Not Activated

Your Machine ID:
{machine_id}

Contact:
+91 7073796485
softwaresdirectory@gmail.com
"""

    with open(LICENCE_FILE, "r") as f:
        stored_key = f.read().strip()

    try:
        lic_machine, lic_expiry, lic_hash = stored_key.split("|")
    except:
        return False, "Invalid licence format"

    if lic_machine != machine_id:
        return False, "Licence not valid for this machine"

    data_string = lic_machine + "|" + lic_expiry
    if generate_hash(data_string) != lic_hash:
        return False, "Licence tampered"

    expiry_date = datetime.datetime.strptime(lic_expiry, "%Y-%m-%d").date()

    if today >= expiry_date:
        return False, "Licence expired"

    if os.path.exists(RUNTIME_FILE):
        with open(RUNTIME_FILE, "r") as f:
            last_run = datetime.datetime.strptime(f.read(), "%Y-%m-%d").date()
        if today < last_run:
            return False, "System date incorrect"

    os.makedirs(APP_DATA_FOLDER, exist_ok=True)
    with open(RUNTIME_FILE, "w") as f:
        f.write(str(today))

    return True, "Valid licence"

# ===================== CHECK LICENCE =====================

valid, message = verify_licence()
if not valid:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Licence Error", message)
    sys.exit()

# =====================
# CONSTANTS
# =====================

DPI = 200

COLORS = ["pink", "blue", "orange", "yellow"]
SIZES = ["6x12", "6x8"]

MONTHS = []
for year in range(2026, 2037):
    for month in ["Jan","Feb","Mar","Apr","May","Jun","Jul",
                  "Aug","Sep","Oct","Nov","Dec"]:
        MONTHS.append(f"{month}{year}")

# =====================
# HELPERS
# =====================

def inch_to_px(inch):
    return int(inch * DPI)

def resize_image(img_path, width_inch, height_inch):
    img = Image.open(img_path).convert("RGB")
    return img.resize((inch_to_px(width_inch),
                       inch_to_px(height_inch)))

def resize_image_original(img_path):
    return Image.open(img_path).convert("RGB")

def template_bg_color(color_name):
    color_name = color_name.lower()
    if "pink" in color_name: return (250,160,190)
    if "blue" in color_name: return (200,250,250)
    if "orange" in color_name: return (250,200,200)
    if "yellow" in color_name: return (252,249,234)
    return (255,255,255)

def draw_job_box(template_img, job_text, job_x, job_y):
    draw = ImageDraw.Draw(template_img)

    left = inch_to_px(job_x)
    top = inch_to_px(job_y)
    width = inch_to_px(1.909)
    height = inch_to_px(0.294)

    draw.rectangle([left, top, left+width, top+height],
                   outline="white", width=2)

    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0,0), job_text, font=font)
    text_w = bbox[2]-bbox[0]
    text_h = bbox[3]-bbox[1]

    draw.text(
        (left+(width-text_w)/2,
         top+(height-text_h)/2),
        job_text,
        fill="black",
        font=font
    )

# =====================
# IMPOSITION ENGINE
# =====================

def get_imposition_groups(total):
    if total != 12:
        groups=[]
        for i in range(0,total,3):
            groups.append(list(range(i,min(i+3,total))))
        return groups

    return [
        [0,1,2],        # 1,2,3
        [11,10,9],      # 12,11,10
        [3,4,5],        # 4,5,6
        [8,7,6]         # 9,8,7
    ]

# =====================
# PDF CREATION
# =====================

def create_pdf(selected_size, color,
               start_month, job_text,
               user_images_list, pdf_name):

    if selected_size == "6x12":
        USER_IMG_W, USER_IMG_H = 7,5
        USER_IMG_X, USER_IMG_Y = 4.5,0.5
        CAL_IMG_W,CAL_IMG_H = None,None
        CAL_IMG_X,CAL_IMG_Y = 0.5,1.04
        JOB_BOX_X,JOB_BOX_Y = 1.295,0.623
        PAGE_POSITIONS=[(50,25),(50,1250),(50,2475)]
    else:
        USER_IMG_W,USER_IMG_H=4,4
        USER_IMG_X,USER_IMG_Y=3.665,1
        CAL_IMG_W,CAL_IMG_H=3,3.36
        CAL_IMG_X,CAL_IMG_Y=0.206,1.204
        JOB_BOX_X,JOB_BOX_Y=0.752,0.735
        PAGE_POSITIONS=[(400,25),(400,1250),(400,2475)]

    template_folder=os.path.join(
        resource_path("templates"),
        selected_size,color)

    template_file=os.path.join(
        template_folder,
        sorted(os.listdir(template_folder))[0])

    # 🔥 CHANGED: RGBA
    templates=[Image.open(template_file).convert("RGBA")
               for _ in range(12)]

    calendar_images=get_calendar_images(start_month,12)

    filled_templates=[]

    for i in range(12):
        tmpl=templates[i].copy()
        draw_job_box(tmpl,job_text,
                     JOB_BOX_X,JOB_BOX_Y)

        # 🔥 Calendar RGBA
        if CAL_IMG_W:
            cal=Image.open(calendar_images[i]).convert("RGBA")
            cal=cal.resize((inch_to_px(CAL_IMG_W),
                            inch_to_px(CAL_IMG_H)))
        else:
            cal=Image.open(calendar_images[i]).convert("RGBA")

        tmpl.paste(cal,
                   (inch_to_px(CAL_IMG_X),
                    inch_to_px(CAL_IMG_Y)),
                   cal)

        if user_images_list:
            user_img=resize_image(
                user_images_list[i%len(user_images_list)],
                USER_IMG_W,USER_IMG_H)

            user_img=user_img.convert("RGBA")

            tmpl.paste(user_img,
                       (inch_to_px(USER_IMG_X),
                        inch_to_px(USER_IMG_Y)),
                       user_img)

        filled_templates.append(tmpl)

    pages=[]
    groups=get_imposition_groups(
        len(filled_templates))

    for group in groups:
        # 🔥 CHANGED: RGBA page
        page=Image.new("RGBA",
                       (2500,3700),
                       template_bg_color(color)+(255,))

        for pos_i,temp_i in enumerate(group):
            page.paste(filled_templates[temp_i],
                       PAGE_POSITIONS[pos_i],
                       filled_templates[temp_i])

        pages.append(page)

    os.makedirs("output",exist_ok=True)
    pdf_path=os.path.join("output",pdf_name)

    # 🔥 VERY IMPORTANT: Convert to RGB before PDF
    pages_rgb=[p.convert("RGB") for p in pages]

    pages_rgb[0].save(pdf_path,
                      save_all=True,
                      append_images=pages_rgb[1:],
                      resolution=DPI)

    return pdf_path

# =====================
# GET CALENDAR IMAGES
# =====================

def get_calendar_images(start_month,total=12):
    folder=resource_path("calendar_images")
    files=sorted([f for f in os.listdir(folder)
                  if f.lower().endswith((".jpg",".png"))])

    year=''.join(filter(str.isdigit,start_month))
    month_name=''.join(
        filter(str.isalpha,start_month)
        ).lower()[:3]

    months=["jan","feb","mar","apr",
            "may","jun","jul",
            "aug","sep","oct",
            "nov","dec"]

    month_num=months.index(month_name)+1
    search=f"{year}_{month_num:02d}_{month_name}"

    start_index=next((i for i,f in enumerate(files)
                     if search in f.lower()),0)

    selected=[]
    for i in range(total):
        selected.append(os.path.join(
            folder,
            files[(start_index+i)%len(files)]))
    return selected

# =====================
# TKINTER UI
# =====================

root=tk.Tk()
root.title("Calendar Maker")
root.geometry("450x600")
root.resizable(False,False)

size_var=tk.StringVar(value=SIZES[0])
color_var=tk.StringVar(value=COLORS[0])
start_month_var=tk.StringVar(value=MONTHS[0])
job_var=tk.StringVar()
pdf_var=tk.StringVar()
user_images_var=tk.StringVar()
user_images_list=[]

ttk.Label(root,text="Select Size").pack(pady=5)
ttk.Combobox(root,values=SIZES,
             textvariable=size_var,
             state="readonly").pack()

ttk.Label(root,text="Select Color").pack(pady=5)
ttk.Combobox(root,values=COLORS,
             textvariable=color_var,
             state="readonly").pack()

ttk.Label(root,text="Select Start Month").pack(pady=5)
ttk.Combobox(root,values=MONTHS,
             textvariable=start_month_var,
             state="readonly").pack()

def select_user_images():
    global user_images_list
    files=filedialog.askopenfilenames(
        title="Select Images",
        filetypes=[("Images","*.jpg *.jpeg *.png")])
    if files:
        user_images_list=list(files)
        user_images_var.set(
            f"{len(files)} images selected")

tk.Button(root,text="Select Images",
          command=select_user_images).pack(pady=10)

tk.Label(root,textvariable=user_images_var).pack()

tk.Label(root,text="Enter Job Number").pack()
tk.Entry(root,textvariable=job_var).pack()

tk.Label(root,text="Enter PDF Name").pack()
tk.Entry(root,textvariable=pdf_var).pack()

def generate_pdf():
    if not job_var.get().strip():
        messagebox.showerror("Error",
                             "Enter Job Number")
        return

    name=pdf_var.get().strip()
    if not name.lower().endswith(".pdf"):
        name+=".pdf"

    try:
        path=create_pdf(
            size_var.get(),
            color_var.get(),
            start_month_var.get(),
            job_var.get(),
            user_images_list,
            name)
        messagebox.showinfo("Success",
                            f"PDF Created:\n{path}")
    except Exception as e:
        messagebox.showerror("Error",str(e))

tk.Button(root,text="Generate PDF",
          command=generate_pdf).pack(pady=20)

root.mainloop()